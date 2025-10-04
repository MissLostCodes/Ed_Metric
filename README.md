# Educhain TutorBench
Educhain TutorBench is a benchmark for evaluating the performance of large language models (LLMs) in the education domain. The benchmark consists of a set of tasks that assess the ability of LLMs to understand and generate text in various educational contexts.


## Models Evaluated

- 'openai/gpt-5'
- 'anthropic/claude-sonnet-4'
- 'google/gemini-2.5-pro' 
- 'x-ai/grok-4-fast:free' 
- 'deepseek/deepseek-v3.2-exp' 
- 'z-ai/glm-4.5'
- 'openai/gpt-4.1' 
- 'moonshotai/kimi-k2-0905' 
- qwen/qwen3-235b-a22b'

#### Default Judge : x-ai/grok-4-fast:free
You can change the judge model in the llm_evaluator.py script . Just change the model name in the LLMEvaluator class(make sure to use official openrouter model id as model 
      Example :
```python
self.judge_model = ChatOpenAI(
model="openai/gpt-4.1",
openai_api_key=self.api_key,
openai_api_base="https://openrouter.ai/api/v1" )
```
)

You can also edit the judge prompt in the judge_prompt.py script in the prompts directory.


## Getting Started
```bash

git clone https://github.com/MissLostCodes/Ed_Metric.git
```

## Installations 

cd into the directory and run
```python

pip install -r requirements.txt
# or if you have uv installed
uv add -r requirements.txt
```
## Environment Variables
Create a .env file in the root directory and add the following environment variables:
```
OPENROUTER_API_KEY=
SUPABASE_URL=
SUPABASE_ANON_KEY=
```

## To evaluate models  follow the  steps below:

- **Step 1** :  Pick any prompt / question / educational task you want to evaluate the LLM on, and pass it as test_prompt to the temporary_eval.py script .
- **Step 2** :  Configure the supabase credentials in the .env file and  in sql editor of supabase run the following query 
```sql
create table public.prompt_workflow (
   id uuid primary key default gen_random_uuid(),
   prompt_id uuid,
   test_prompt text,
   all_models_response text,
   judge_response text,
   created_at timestamp with time zone default now()
 );
```
- **Step 3** :  Run the **temporary_eval.py** script with the chosen prompt and the model you want to evaluate.
```bash
uv run temporary_eval.py
```



