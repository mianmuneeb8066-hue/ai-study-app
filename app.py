"""
AI Study Q&A App
================
A single-file Streamlit application that lets students pick their Class and
Subject, then ask study questions which are answered by Google's Gemini
model (via the `google-generativeai` SDK).
 
DEPLOYMENT NOTES (Streamlit Cloud):
- Put this file in a GitHub repo as `app.py`.
- Add a `requirements.txt` file next to it containing:
    streamlit
    google-generativeai
- No secrets need to be pre-configured — the user pastes their own Gemini
  API key into the app at runtime (kept only in that session's memory).
 
Get a free Gemini API key at: https://aistudio.google.com/app/apikey
"""
 
import streamlit as st
import google.generativeai as genai
 
# --------------------------------------------------------------------------
# PAGE CONFIG (must be the first Streamlit command)
# --------------------------------------------------------------------------
st.set_page_config(
    page_title="AI Study Q&A App",
    page_icon="📚",
    layout="centered",
)
 
# --------------------------------------------------------------------------
# CONSTANTS
# --------------------------------------------------------------------------
# Subjects offered per class.
# NOTE: The original spec only listed subjects for 9th & 10th explicitly
# ("Math, Physics, Chemistry, Biology, English"). For 11th & 12th, most
# school boards split students into streams (Science/Commerce/Arts) with
# different subjects. Since that detail wasn't specified, I've made a
# reasonable assumption below: 11th & 12th get the same core list PLUS
# "Computer Science" as an extra option. Feel free to edit SUBJECTS_BY_CLASS
# if your curriculum differs.
SUBJECTS_BY_CLASS = {
    "9th": ["Math", "Physics", "Chemistry", "Biology", "English"],
    "10th": ["Math", "Physics", "Chemistry", "Biology", "English"],
    "11th": ["Math", "Physics", "Chemistry", "Biology", "English", "Computer Science"],
    "12th": ["Math", "Physics", "Chemistry", "Biology", "English", "Computer Science"],
}
 
GEMINI_MODEL_NAME = "gemini-2.0-flash"  # fast + free-tier friendly
 
# --------------------------------------------------------------------------
# SESSION STATE INITIALIZATION
# --------------------------------------------------------------------------
if "gemini_api_key" not in st.session_state:
    st.session_state.gemini_api_key = ""
 
if "chat_history" not in st.session_state:
    # Each entry: {"question": str, "answer": str, "class": str, "subject": str}
    st.session_state.chat_history = []
 
if "model_configured" not in st.session_state:
    st.session_state.model_configured = False
 
 
# --------------------------------------------------------------------------
# HELPER FUNCTIONS
# --------------------------------------------------------------------------
def configure_gemini(api_key: str) -> bool:
    """Configure the google.generativeai SDK with the given API key.
 
    Returns True on success, False if configuration/validation fails.
    """
    try:
        genai.configure(api_key=api_key)
        return True
    except Exception as exc:  # noqa: BLE001 - show any config error to the user
        st.error(f"Failed to configure Gemini API: {exc}")
        return False
 
 
def ask_gemini(question: str, class_level: str, subject: str) -> str:
    """Send the student's question to Gemini with helpful context and
    return the model's text answer.
    """
    # Build a system-style instruction so answers are pitched at the
    # right grade level and stay on-topic for the chosen subject.
    prompt = f"""
You are a friendly, patient, and knowledgeable tutor helping a {class_level}
grade / class student with the subject: {subject}.
 
Explain answers clearly and simply, appropriate for a {class_level} class
student. Use short paragraphs, and where helpful, use bullet points or
step-by-step explanations (e.g., for Math/Physics/Chemistry numericals).
Avoid unnecessary jargon. If the question is unrelated to {subject}, gently
mention that but still try to help.
 
Student's question:
{question}
"""
    try:
        model = genai.GenerativeModel(GEMINI_MODEL_NAME)
        response = model.generate_content(prompt)
        return response.text
    except Exception as exc:  # noqa: BLE001 - surface API errors to the user
        return f"⚠️ Error while contacting Gemini API: {exc}"
 
 
# --------------------------------------------------------------------------
# UI - HEADER
# --------------------------------------------------------------------------
st.title("📚 AI Study Q&A App")
st.caption("Ask your homework questions and get instant, class-appropriate explanations powered by Google Gemini.")
 
# --------------------------------------------------------------------------
# UI - STEP 1: API KEY INPUT
# --------------------------------------------------------------------------
with st.expander("🔑 Step 1: Enter your Google Gemini API Key", expanded=not st.session_state.model_configured):
    st.write(
        "Don't have a key? Get a free one at "
        "[Google AI Studio](https://aistudio.google.com/app/apikey)."
    )
 
    api_key_input = st.text_input(
        "Gemini API Key",
        type="password",
        value=st.session_state.gemini_api_key,
        placeholder="Paste your API key here (e.g. AIza...)",
        help="Your key is stored only in this browser session and is never saved on a server.",
    )
 
    if st.button("Save & Connect"):
        if not api_key_input.strip():
            st.warning("Please enter a valid API key.")
        else:
            st.session_state.gemini_api_key = api_key_input.strip()
            success = configure_gemini(st.session_state.gemini_api_key)
            st.session_state.model_configured = success
            if success:
                st.success("✅ Connected to Gemini successfully!")
 
# If a key already exists in session state (from a previous run in this
# session) but the SDK hasn't been (re)configured yet in this rerun, do it
# quietly so the user doesn't have to click "Save & Connect" every time.
if st.session_state.gemini_api_key and not st.session_state.model_configured:
    st.session_state.model_configured = configure_gemini(st.session_state.gemini_api_key)
 
# Stop here until the user provides a working API key.
if not st.session_state.model_configured:
    st.info("👆 Please enter your Gemini API key above to start asking questions.")
    st.stop()
 
st.divider()
 
# --------------------------------------------------------------------------
# UI - STEP 2: CLASS AND SUBJECT SELECTION
# --------------------------------------------------------------------------
st.subheader("🎓 Step 2: Select Class & Subject")
 
col1, col2 = st.columns(2)
 
with col1:
    selected_class = st.selectbox(
        "Select your Class",
        options=list(SUBJECTS_BY_CLASS.keys()),
        index=0,
    )
 
with col2:
    # Subject options update dynamically based on the class chosen above.
    subject_options = SUBJECTS_BY_CLASS[selected_class]
    selected_subject = st.selectbox(
        "Select Subject",
        options=subject_options,
        index=0,
    )
 
st.divider()
 
# --------------------------------------------------------------------------
# UI - STEP 3: ASK A QUESTION
# --------------------------------------------------------------------------
st.subheader("💬 Step 3: Ask Your Question")
 
question = st.text_area(
    f"Type your {selected_subject} question for Class {selected_class}",
    placeholder="e.g., Explain Newton's Second Law with an example.",
    height=120,
)
 
ask_col, clear_col = st.columns([3, 1])
 
with ask_col:
    ask_clicked = st.button("🚀 Get Answer", type="primary", use_container_width=True)
 
with clear_col:
    clear_clicked = st.button("🗑️ Clear History", use_container_width=True)
 
if clear_clicked:
    st.session_state.chat_history = []
    st.rerun()
 
if ask_clicked:
    if not question.strip():
        st.warning("Please type a question first.")
    else:
        with st.spinner("Thinking... 🤔"):
            answer = ask_gemini(question.strip(), selected_class, selected_subject)
 
        # Save to history (most recent first when displayed later)
        st.session_state.chat_history.append(
            {
                "question": question.strip(),
                "answer": answer,
                "class": selected_class,
                "subject": selected_subject,
            }
        )
 
# --------------------------------------------------------------------------
# UI - ANSWER + HISTORY DISPLAY
# --------------------------------------------------------------------------
if st.session_state.chat_history:
    st.divider()
    st.subheader("📝 Answers")
 
    # Show most recent question/answer first.
    for entry in reversed(st.session_state.chat_history):
        with st.container(border=True):
            st.markdown(f"**🧑‍🎓 Question** _(Class {entry['class']} · {entry['subject']})_")
            st.write(entry["question"])
            st.markdown("**🤖 Answer**")
            st.write(entry["answer"])
else:
    st.caption("Your questions and answers will appear here once you ask something.")
 
# --------------------------------------------------------------------------
# FOOTER
# --------------------------------------------------------------------------
st.divider()
st.caption("Built with Streamlit + Google Gemini. Your API key is never stored on any server — only in your browser session.")
