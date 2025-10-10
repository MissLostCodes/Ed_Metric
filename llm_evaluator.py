import os
from dotenv import load_dotenv
from langchain_openai import ChatOpenAI
from langchain_core.prompts import ChatPromptTemplate
from utils import get_supabase_client, save_model_responses_row, save_parsed_scores
from judge_parser import parse_scores
import concurrent.futures

load_dotenv()

from model_use import MODEL_MAP

class LLMEvaluator:
    def __init__(self, api_key: str = None):
        """Initialize evaluator with an API key (prefer passed key over env)."""
        # Prefer explicit API key argument; fall back to env var for backward compatibility
        self.api_key = api_key or os.getenv("OPENROUTER_API_KEY")
        if not self.api_key:
            raise ValueError("OPENROUTER_API_KEY missing - provide via constructor or environment")
        self.supabase = get_supabase_client()

        # configure judge model (use JUDGE_MODEL env if set)
        judge_id = os.getenv("JUDGE_MODEL", "x-ai/grok-4-fast")
        # Use 'api_key' kwarg to match different client signatures
        self.judge_model = ChatOpenAI(
            model=judge_id,
            openai_api_key=self.api_key,
            openai_api_base="https://openrouter.ai/api/v1"
        )
        # load prompt template text from prompts/judge_prompt.py
        from prompts.judge_prompt import JUGDE_PROMPT as SYSTEM_PROMPT
        self.system_prompt = SYSTEM_PROMPT

    def judge_model_invoke(self, prompt: str, system_prompt: str = None):
        """Invoke the judge model with a prompt, providing the system prompt (defaults to template)."""
        sys_prompt = system_prompt or self.system_prompt_template
        prompt_template = ChatPromptTemplate([
            ("system", "{sys_prompt}" ),
            ("user", "{user_prompt}")
        ])
        chain = prompt_template | self.judge_model
        try:
            response = chain.invoke({ "sys_prompt": sys_prompt , "user_prompt": prompt})
            return getattr(response, "content", str(response))
        except Exception as e:
            print(f"Error invoking judge model: {e}")
            return f"Error invoking judge model: {e}"

    def store_prompt(self, prompt_text: str) -> str:
        resp = self.supabase.table("prompts").insert({"prompt_text": prompt_text}).execute()
        return resp.data[0]["id"]

    def store_model_responses(self, prompt_id: str, model_responses: dict):
        """
        model_responses: mapping model_name -> {'content':..., 'error':...}
        We map each response into the DB columns using MODEL_MAP. If model errors, store null.
        """
        db_row = {}
        for model_name, out in model_responses.items():
            db_col = MODEL_MAP.get(model_name)
            text = out.get("content") if out and out.get("content") else None
            db_row[db_col] = text
        # Insert a single row with all model columns
        save_model_responses_row(self.supabase, prompt_id, db_row)

    def _judge_and_store(self, prompt_id, model_name, prompt, judge_model, supabase, system_prompt):
        """Helper to invoke judge, parse, and store results in a DRY way."""
        try:
            # Use centralized invocation to ensure system prompt is passed consistently
            eval_text = self.judge_model_invoke(prompt, system_prompt)
        except Exception as e:
            eval_text = f"Error during evaluation: {str(e)}"
        parsed = parse_scores(eval_text)
        scores = parsed.get("scores", {})
        winner = parsed.get("winner")
        margin = parsed.get("margin")
        save_parsed_scores(
            supabase,
            prompt_id=prompt_id,
            model_name=model_name,
            scores=scores,
            evaluation_text=eval_text,
            judge_model=getattr(self.judge_model, 'model', str(self.judge_model)),
            winner=winner,
            margin=margin
        )
        return {"evaluation": eval_text, "scores": scores, "winner": winner, "margin": margin}

    def get_prompt_responses(self, prompt_id=None, prompt_text=None):
        """Retrieve prompt and responses from database."""
        if prompt_id:
            prompt_result = self.supabase.table("prompts").select("*").eq("id", prompt_id).execute()
            if not prompt_result.data:
                raise ValueError(f"No prompt found with ID: {prompt_id}")
            prompt_data = prompt_result.data[0]
        elif prompt_text:
            prompt_result = self.supabase.table("prompts")\
                .select("*")\
                .eq("prompt_text", prompt_text)\
                .order("created_at", desc=True)\
                .limit(1)\
                .execute()
            if not prompt_result.data:
                raise ValueError(f"No prompt found with text: {prompt_text}")
            prompt_data = prompt_result.data[0]
            prompt_id = prompt_data["id"]
        else:
            raise ValueError("Either prompt_id or prompt_text must be provided")

        responses_result = self.supabase.table("model_responses")\
            .select("*")\
            .eq("prompt_id", prompt_id)\
            .execute()
        if not responses_result.data:
            raise ValueError(f"No responses found for prompt ID: {prompt_id}")
        return prompt_data, responses_result.data

    def run_evaluation(self, prompt_id=None, prompt_text=None, comparative=True):
        """Main evaluation function (refactored for robust winner/margin handling)"""
        print("🔍 Starting LLM Evaluation...")
        prompt_data, responses = self.get_prompt_responses(prompt_id, prompt_text)
        prompt_id = prompt_data["id"]
        prompt_text = prompt_data["prompt_text"]
        print(f"📝 Evaluating prompt: {prompt_text[:100]}...")
        print(f"🤖 Found {len(responses)} model responses")
        valid_responses = [r for r in responses if r['response_content'] and not r['response_error']]
        if not valid_responses:
            print("❌ No valid responses found to evaluate")
            return
        results = {}
        if comparative and len(valid_responses) > 1:
            print("🔄 Running comparative evaluation...")
            # Build comparative prompt
            response_text = ""
            for i, resp in enumerate(valid_responses, 1):
                response_text += f"\n**Response {chr(64+i)} ({resp['model_name']}):**\n{resp['response_content']}\n"
            evaluation_prompt = f"""
{self.system_prompt_template}

## Comparative Evaluation Task

**Teaching Scenario/Student Question:**
{prompt_text}

**AI Model Responses:**
{response_text}

Please evaluate these responses using the comparative evaluation framework. Provide head-to-head scores and determine the winner.
"""
            comp_result = self._judge_and_store(
                prompt_id=prompt_id,
                model_name="comparative",
                prompt=evaluation_prompt,
                judge_model=self.judge_model,
                supabase=self.supabase,
                system_prompt=self.system_prompt_template
            )
            results['comparative'] = comp_result
            print("✅ Comparative evaluation completed")
        # Individual evaluations
        results['models'] = {}
        for resp in valid_responses:
            model_name = resp['model_name']
            content = resp['response_content']
            single_prompt = f"""
{self.system_prompt_template}

## Evaluation Task

**Teaching Scenario/Student Question:**
{prompt_text}

**AI Model Response ({model_name}):**
{content}

Please evaluate this response using the framework provided. Provide scores for all dimensions and follow the output format.
"""
            indiv_result = self._judge_and_store(
                prompt_id=prompt_id,
                model_name=model_name,
                prompt=single_prompt,
                judge_model=self.judge_model,
                supabase=self.supabase,
                system_prompt=self.system_prompt_template
            )
            results['models'][model_name] = indiv_result
        return results


    def judge_all_responses(self, prompt_id: str, prompt_text: str, model_responses: dict, expected_output: str = None):
           valid_responses = []
           for model_name, out in model_responses.items():
               content = out.get("content")
               if content:
                   valid_responses.append({"model_name": model_name, "response_content": content})
           results = {}

           # Comparative evaluation (sequential)
           if len(valid_responses) > 1:
               response_text = ""
               for i, resp in enumerate(valid_responses, 1):
                   response_text += f"\n**Response {chr(64+i)} ({resp['model_name']}):**\n{resp['response_content']}\n"
               evaluation_prompt = f"""
       {self.system_prompt}
       
       ## Comparative Evaluation Task
       
       **Teaching Scenario/Student Question:**
       {prompt_text}
       
       **AI Model Responses:**
       {response_text}
       
       Please evaluate these responses using the comparative evaluation framework. Provide head-to-head scores and determine the winner.
       """
               comp_result = self._judge_and_store(
                   prompt_id=prompt_id,
                   model_name="comparative",
                   prompt=evaluation_prompt,
                   judge_model=self.judge_model,
                   supabase=self.supabase,
                   system_prompt=self.system_prompt
               )
               results['comparative'] = comp_result['evaluation']
               results['winner'] = comp_result['winner']
               results['margin'] = comp_result['margin']

           # Individual evaluations (parallelized)
           results['models'] = {}
           with concurrent.futures.ThreadPoolExecutor(max_workers=min(8, len(valid_responses))) as executor:
               future_to_model = {}
               for resp in valid_responses:
                   model_name = resp['model_name']
                   content = resp['response_content']
                   single_prompt = f"""
       {self.system_prompt}
       
       ## Evaluation Task
       
       **Teaching Scenario/Student Question:**
       {prompt_text}
       
       **AI Model Response ({model_name}):**
       {content}
       
       Please evaluate this response using the framework provided. Provide scores for all dimensions and follow the output format.
       """
                   future = executor.submit(
                       self._judge_and_store,
                       prompt_id,
                       model_name,
                       single_prompt,
                       self.judge_model,
                       self.supabase,
                       self.system_prompt
                   )
                   future_to_model[future] = model_name

               for future in concurrent.futures.as_completed(future_to_model):
                   model_name = future_to_model[future]
                   try:
                       indiv_result = future.result()
                       results['models'][model_name] = indiv_result
                   except Exception as e:
                       results['models'][model_name] = {"evaluation": str(e), "scores": {}, "winner": None, "margin": None}

           return results