import json
import os
import streamlit as st
from groq import Groq

MODEL_ID = "llama-3.1-8b-instant"

st.set_page_config(page_title="AI Quiz Generator", page_icon="🧠", layout="centered")
st.title("AI Quiz Generator")
st.caption("Powered by Groq API free tier")

api_key = os.getenv("GROQ_API_KEY", "").strip()
with st.sidebar:
    st.header("Setup")
    if not api_key:
        api_key = st.text_input("Groq API Key", type="password", placeholder="gsk_...")
    difficulty = st.selectbox("Difficulty", ["Easy", "Medium", "Hard"])
    num_questions = st.slider("Number of questions", min_value=1, max_value=10, value=5)


def generate_quiz(client: Groq, topic: str, difficulty_level: str, count: int) -> list[dict]:
    prompt = (
        f"Create {count} {difficulty_level.lower()} multiple-choice quiz questions about '{topic}'.\n"
        "Return ONLY valid JSON matching this schema:\n"
        "{\n"
        '  "questions": [\n'
        "    {\n"
        '      "question": "string",\n'
        '      "options": ["Option A", "Option B", "Option C", "Option D"],\n'
        '      "answer": "Exact string from options",\n'
        '      "explanation": "Brief 1-2 sentence explanation"\n'
        "    }\n"
        "  ]\n"
        "}"
    )

    completion = client.chat.completions.create(
        model=MODEL_ID,
        messages=[
            {
                "role": "system",
                "content": "You are a precise quiz creator that always outputs valid JSON.",
            },
            {"role": "user", "content": prompt},
        ],
        temperature=0.5,
        response_format={"type": "json_object"},
    )

    raw_content = completion.choices[0].message.content or "{}"
    data = json.loads(raw_content)
    questions = data.get("questions", [])
    if not isinstance(questions, list) or not questions:
        raise ValueError("Model returned an empty or invalid question list.")
    return questions


topic = st.text_input("Enter a quiz topic", placeholder="e.g., World Capitals, Python Basics, Photosynthesis")

if st.button("Generate Quiz", type="primary"):
    if not api_key:
        st.error("Please enter your Groq API key in the sidebar or set GROQ_API_KEY.")
    elif not topic.strip():
        st.warning("Please enter a topic first.")
    else:
        with st.spinner("Generating questions..."):
            try:
                groq_client = Groq(api_key=api_key)
                st.session_state["quiz_questions"] = generate_quiz(
                    groq_client, topic.strip(), difficulty, num_questions
                )
                st.session_state["submitted"] = False
            except Exception as exc:
                st.error(f"Could not generate quiz: {exc}")

questions = st.session_state.get("quiz_questions")
if questions:
    st.divider()
    user_answers = {}

    for idx, q in enumerate(questions):
        q_text = q.get("question", f"Question {idx + 1}")
        options = q.get("options", [])
        if not options:
            continue
        choice = st.radio(
            f"**{idx + 1}. {q_text}**",
            options,
            key=f"q_{idx}",
            index=None,
        )
        user_answers[idx] = choice

    if st.button("Submit Answers"):
        st.session_state["submitted"] = True

    if st.session_state.get("submitted"):
        score = 0
        st.subheader("Results")
        for idx, q in enumerate(questions):
            correct = q.get("answer", "")
            explanation = q.get("explanation", "")
            picked = user_answers.get(idx)
            is_correct = picked == correct
            if is_correct:
                score += 1
                st.success(f"Q{idx + 1}: Correct ({correct})")
            else:
                st.error(f"Q{idx + 1}: Your answer: {picked or 'None'} | Correct: {correct}")
            if explanation:
                st.caption(explanation)

        st.info(f"Final Score: {score} / {len(questions)}")