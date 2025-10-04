# IN TEST PROMPT PASTE THE PROBLEM/DOUBT/QUESTION YOU WANT TO TEST THE MODELS WITH


from model_use import get_responses_from_models , model_list
import os
from llm_evaluator import LLMEvaluator
import uuid

api_key = os.getenv("OPENROUTER_API_KEY")
#test_prompt = "Explain the theory of relativity in just one line ."

test_prompt =""" 
In June 2024, the Chang’e 6 probe completed the first sample-return mission from the far side of the Moon. As shown in the diagram, the probe flies around the Moon in a circular orbit 1, then at point A performs an orbital transfer into an elliptical orbit 2, with point B as the apolune (farthest point from the Moon). Regarding the Chang’e 6 probe, which of the following statements is correct?

physics gaokao question
A. During the movement from point A to point B along orbit 2, the kinetic energy gradually decreases.
B. During the movement from point A to point B along orbit 2, the acceleration gradually increases.
C. The mechanical energy on orbit 2 is equal to that on orbit 1.
D. The mass of the Moon can be calculated using the gravitational constant and the orbital period of orbit 1.
Give a proper explanation for your answer.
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





