from langchain_openai import ChatOpenAI
from concurrent.futures import ThreadPoolExecutor, as_completed
from typing import Dict

MODEL_MAP = {
    "openai/gpt-5": "openai_gpt_5",
    "anthropic/claude-sonnet-4.5": "anthropic_claude_sonnet_4_5",
    "google/gemini-2.5-pro": "google_gemini_2_5_pro",
    "x-ai/grok-4-fast": "x_ai_grok_4_fast",
    "deepseek/deepseek-v3.2-exp": "deepseek_v3_2",
    "z-ai/glm-4.5": "z_ai_glm_4_5",
    "openai/gpt-4.1": "openai_gpt_4_1",
    "moonshotai/kimi-k2-0905": "moonshot_kimi_k2",
    "qwen/qwen3-235b-a22b": "qwen_qwen3_235b",
}

# Export a stable list of model names for UI and orchestration
model_list = list(MODEL_MAP.keys())

def query_single_model(model_name: str, prompt: str, api_key: str):
    try:
        model = ChatOpenAI(
            model=model_name,
            openai_api_key=api_key,
            openai_api_base="https://openrouter.ai/api/v1",
        )
        resp = model.invoke(prompt)
        content = getattr(resp, "content", str(resp))
        return model_name, {"content": content, "error": None}
    except Exception as e:
        return model_name, {"content": None, "error": str(e)}

def get_responses_from_models(prompt: str, api_key: str, model_list=None, max_workers: int = None) -> Dict[str, dict]:
    if model_list is None:
        model_list = list(MODEL_MAP.keys())
    if max_workers is None:
        max_workers = min(8, len(model_list))

    results = {}
    with ThreadPoolExecutor(max_workers=max_workers) as ex:
        futures = {ex.submit(query_single_model, m, prompt, api_key): m for m in model_list}
        for fut in as_completed(futures):
            model_name = futures[fut]
            try:
                mname, result = fut.result()
                results[mname] = result
            except Exception as e:
                results[model_name] = {"content": None, "error": str(e)}
    return results
