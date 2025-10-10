import streamlit as st
import os
import matplotlib.pyplot as plt

from dotenv import load_dotenv
load_dotenv()

from model_use import get_responses_from_models, model_list
from llm_evaluator import LLMEvaluator
from utils import append_scores_to_csv, get_supabase_client, compute_rankings_from_csv


CSV_PATH = "evaluations.csv"

st.set_page_config(page_title="Educhain TutorBench Evaluator", layout="wide", initial_sidebar_state="expanded")
st.markdown(
    """
    <style>
    .main, .block-container { background-color: #0f1724; color: #ffffff; }
    .stButton>button { background-color: #2563eb; color: white; }
    </style>
    """,
    unsafe_allow_html=True
)
st.title("🚀 Educhain TutorBench - Evaluation Interface")
st.markdown("Enter a teaching prompt, click **Run evaluation**. Judge output will be parsed and stored; use **View rankings** to visualise final ranking.")
    # Display the list of models being tested
st.subheader("Models Being Tested")
try:
    st.write("-  " + "\n- ".join(model_list))
except Exception:

    st.write("Model list not available")

with st.sidebar:
        st.markdown(
            "<div style='text-align: center; margin: 2px 0;'>"
            "<a href='https://www.buildfastwithai.com/  ' target='_blank' style='text-decoration: none;'>"
            "<div style='border: 2px solid #e0e0e0; border-radius: 6px; padding: 4px; "
            "background: linear-gradient(145deg, #ffffff, #f5f5f5); "
            "box-shadow: 0 2px 6px rgba(0,0,0,0.1); "
            "transition: all 0.3s ease; display: inline-block; width: 100%;'>"
            "<img src='https://github.com/Shubhwithai/chat-with-qwen/blob/main/company_logo.png?raw=true  ' "
            "style='width: 100%; max-width: 100%; height: auto; border-radius: 8px; display: block;' "
            "alt='Build Fast with AI Logo'>"
            "</div></a></div>", unsafe_allow_html=True
        )
        st.header("🔑 Configuration")
        api_key = st.text_input("Enter your OpenRouter API key", type="password")

        # Rankings control (show in main area)
        if st.button("View rankings"):
            st.session_state['show_rankings'] = True


        st.markdown("---")
        st.markdown("Environment:")
        st.code(f"OpenRouter key set: {bool(api_key)}")
        st.markdown("🔍 Judge Model: `Grok-4-Fast` ")
        st.markdown("---")
        st.subheader("📊 Metrics Being Tested")
        st.write(
                "- **Confusion Recognition**: Identifies the student's specific confusion point and current understanding level."
                "\n- **Adaptive Response**: Tailors the response to the student's level, emotional state, and specific need."
                "\n- **Learning Facilitation**: Ensures the student understands and can apply the concept."
                "\n- **Strategic Decision-Making**: Chooses the best approach (direct answer, guided discovery, etc.) for the student."
                "\n- **Engagement & Emotional Intelligence**: Addresses the student's emotional state and maintains motivation."
                "\n- **Knowledge Pillar**: Demonstrates accurate subject knowledge and correctness in solving the student's question."
                "\n- **Error Analysis**: Diagnoses the student's specific error or misconception and offers actionable feedback."
                "\n- **Adaptive Capability**: Adjusts the content complexity to match the student's needs."
                "\n- **Curriculum Awareness**: Aligns with age/developmental appropriateness and curriculum."
                "\n- **Explanation Ability**: Provides clear and pedagogically sound explanations."
            )
        st.markdown("""<div class="sidebar-footer">
                        <p>❤️ Built by <a href="https://buildfastwithai.com  " target="_blank">Build Fast with AI</a></p>
                    </div> """, unsafe_allow_html=True)

# require api key before proceeding
if not api_key:
    st.warning("🔑 Please enter your OpenRouter API key to proceed.")
    st.stop()

# Use the API key the user provided (don't rely on env var here)
API_KEY = api_key


prompt_text = st.text_area("Test prompt / question", height=240)
# New: optional expected output (for judge to compare against)
expected_output = st.text_area("Optional expected output (for judge comparison)", height=120)
run_btn = st.button("Run evaluation")

# Pass API key into evaluator so it doesn't read from env
evaluator = LLMEvaluator(api_key=API_KEY)
supabase = get_supabase_client()

# Ensure session state key exists
if 'show_rankings' not in st.session_state:
    st.session_state['show_rankings'] = False

# Render rankings in the main area when requested from the sidebar
if st.session_state.get('show_rankings'):
    st.subheader("Rankings & Insights")
    if os.path.exists(CSV_PATH):
        avg = compute_rankings_from_csv(CSV_PATH)
        st.write("Average score per model (across prompts & metrics)")
        st.dataframe(avg)
        # plot ranking in main area
        fig, ax = plt.subplots(figsize=(8, 4))
        ax.barh(avg['model_name'], avg['score'])
        ax.set_xlabel("Average score")
        ax.set_title("Model ranking (higher is better)")
        st.pyplot(fig)
    else:
        st.warning("No evaluations yet. Run an evaluation first.")

if run_btn and prompt_text.strip():
    st.info("Storing prompt and running models...")
    prompt_id = evaluator.store_prompt(prompt_text)

    # 1) get model responses concurrently
    model_responses = get_responses_from_models(prompt_text, API_KEY)

    # 2) store model responses into model_responses table (per-column)
    evaluator.store_model_responses(prompt_id, model_responses)

    st.success("Model responses collected and stored.")

    # 3) call judge to evaluate comparative + individual and parse scores
    st.info("Invoking judge model and parsing scores (may take a few seconds)...")
    results = evaluator.judge_all_responses(prompt_id, prompt_text, model_responses, expected_output=expected_output)

    # 4) display judge comparative text
    st.subheader("Judge (Comparative) Output")
    st.write(results.get("comparative"))

    # 5) show per-model parsed scores and append to CSV
    st.subheader("Parsed Scores (per model)")
    rows = []
    for model_name, data in results.get("models", {}).items():
        scores = data.get("scores") or {}
        st.markdown(f"**{model_name}**")
        st.json(scores)
        # Append to CSV for global ranking
        if scores:
            append_scores_to_csv(CSV_PATH, prompt_id, prompt_text, model_name, scores)
    st.success("Parsed scores appended to CSV.")

    # --- Improved: show model responses in expanders with evaluation details ---
    st.subheader("All Model Responses (raw)")
    for mname, resp in model_responses.items():
        with st.expander(mname, expanded=False):
            content = resp.get("content") if resp else None
            error = resp.get("error") if resp else None
            if content:
                st.markdown("**Model output (raw):**")
                st.code(content, language="text")
            else:
                st.markdown("**Model output (raw):**")
                st.write("(no content)")
            if error:
                st.error(f"Model error: {error}")

            # If judge evaluation exists for this model, show the raw evaluation and parsed scores
            eval_data = results.get("models", {}).get(mname)
            if eval_data:
                st.markdown("**Judge evaluation (raw):**")
                st.code(eval_data.get("evaluation", ""), language="text")
                st.markdown("**Parsed scores:**")
                st.json(eval_data.get("scores") or {})
    # ---------------------------------------------------------------

    st.balloons()
