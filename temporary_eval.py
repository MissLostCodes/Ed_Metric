# IN TEST PROMPT PASTE THE PROBLEM/DOUBT/QUESTION YOU WANT TO TEST THE MODELS WITH

#DEPRECATED
from model_use import get_responses_from_models , model_list
import os
from llm_evaluator import LLMEvaluator
import uuid

api_key = os.getenv("OPENROUTER_API_KEY")
#test_prompt = "Explain the theory of relativity in just one line ."

test_prompt =""" 
A bar of mass 𝑀 = 1.00 kg and length 𝐿 = 0.20 m is lying on a horizontal frictionless surface. One
end of the bar is pivoted at a point about which it is free to rotate. A small mass 𝑚 = 0.10 kg is
moving on the same horizontal surface with 5.00 m/s
speed on a path perpendicular to the bar. It
hits the bar at a distance 𝐿/2 from the pivoted end and returns back on the same path with speed v.
After this elastic collision, the bar rotates with an angular velocity 𝜔. Which of the following
statement is correct?
(A) 𝜔 = 6.98 rad/ s and v = 4.30 m /s
(B) 𝜔 = 3.75 rad /s and v = 4.30 m /s
(C) 𝜔 = 3.75 rad/ s and v = 10.0 m/ s
(D) 𝜔 = 6.80 rad/ s and v = 4.10 m /s
Limit your response to 300 words.
"""
#If not specified then limit your response to 200 words
# 1. Instantiate evaluator
evaluator = LLMEvaluator()

# 2. Generate a unique prompt_id for this workflow
prompt_id = str(uuid.uuid4())

# 3. Get model responses
models_response = get_responses_from_models(model_list, test_prompt, api_key)

# 4. Aggregate all responses into a single string for judge
responses_text = ""
for i, (model_name, response) in enumerate(models_response.items(), 1):
    content = getattr(response, "content", str(response))
    responses_text += f"\n**Response {chr(64+i)} ({model_name}):**\n{content}\n"

print("===============================================================================================================" )
print("Model Responses:")
for model_name, response in models_response.items():
    content = getattr(response, "content", str(response))
    print(f"{model_name}: {content}")
print(":===============================================================================================================")


# 5. Judge all responses together
comparative_prompt = f"""
{evaluator.system_prompt}

## Comparative Evaluation Task

**Teaching Scenario/Student Question/Problem Asked :**
{test_prompt}

**AI Model Responses:**
{responses_text}

Please evaluate these responses using the comparative evaluation framework. Provide head-to-head scores and determine the winner.
"""

judge_response = evaluator.judge_model_invoke(comparative_prompt)

# 6. Store everything in one row in prompt_workflow
evaluator.store_full_workflow(
    prompt_id=prompt_id,
    test_prompt=test_prompt,
    all_models_response=responses_text,
    judge_response=judge_response
)

print("Judge Model Comparative Response:")
print("Judge Model Response:===============================================================================================================" )
print(judge_response)
print ("==============================================================================================================================")





