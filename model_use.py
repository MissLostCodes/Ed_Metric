from langchain_openai import ChatOpenAI
import os


proprietary_models = ['openai/gpt-5', 'anthropic/claude-sonnet-4', 'google/gemini-2.5-pro' , 'x-ai/grok-4-fast:free' , 'deepseek/deepseek-v3.2-exp' , 'z-ai/glm-4.5']

open_source_models = ['openai/gpt-4.1' ,  'moonshotai/kimi-k2-0905' , 'qwen/qwen3-235b-a22b']

model_list = proprietary_models + open_source_models


from concurrent.futures import ThreadPoolExecutor

def get_responses_from_models(model_list, prompt, api_key):
    """
    Get responses from multiple models for a given prompt concurrently.
    
    Args:
        model_list: List of model names to query
        prompt: The prompt to send to all models
        api_key: API key for OpenRouter
    
    Returns:
        Dictionary with model names as keys and responses as values
    """
    def query_single_model(model_name):
        try:
            model = ChatOpenAI(
                model=model_name,
                openai_api_key=api_key,
                openai_api_base="https://openrouter.ai/api/v1",

            )
            
            response = model.invoke(prompt)
            return model_name, response
            
        except Exception as e:
            return model_name, f"Error: {str(e)}"
    
    responses = {}
    
    # Use ThreadPoolExecutor to make all API calls concurrently
    with ThreadPoolExecutor(max_workers=len(model_list)) as executor:
        future_to_model = {executor.submit(query_single_model, model_name): model_name 
                          for model_name in model_list}
        
        for future in future_to_model:
            model_name, response = future.result()
            responses[model_name] = response
    
    return responses



