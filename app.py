# -----------------------------
# IMPORTS
# -----------------------------
import streamlit as st
from google import genai
from google.genai import types
from reportlab.lib.pagesizes import letter
from reportlab.pdfgen import canvas
from textwrap import wrap
import datetime
import os

# -----------------------------
# CONFIG
# -----------------------------
PROJECT_ID = "vf-grp-gbissdbx-dev-1"
LOCATION = "europe-west1"
MODEL = "gemini-2.5-pro"

os.makedirs("history", exist_ok=True)

st.set_page_config(page_title="Qlik AI Agent", layout="wide")

st.title("Qlik AI Agent ")
st.write("Analyze Qlik dashboards using AI Agentns ")

# -----------------------------
# CLIENT
# -----------------------------
@st.cache_resource
def get_client():
    return genai.Client(
        vertexai=True,
        project=PROJECT_ID,
        location=LOCATION,
    )

# -----------------------------
# GEMINI TEXT CALL
# -----------------------------
def ask_gemini(prompt):
    client = get_client()
    try:
        response = client.models.generate_content(
            model=MODEL,
            contents=prompt,
            config=types.GenerateContentConfig(
                temperature=0.2,
                max_output_tokens=4000,
            ),
        )
        return response.text
    except Exception as e:
        st.error(f"Error: {e}")
        return "Model error"

# -----------------------------
# GEMINI VISION AGENT (MAIN)
# -----------------------------
def analyze_image(image_bytes):

    client = get_client()

    prompt = """
You are a Senior Business Consultant.

Analyze the Qlik dashboard screenshot and generate business insights.

DO NOT describe visuals.

Use bullet points only.

EXECUTIVE SUMMARY:
- Key points

KEY FINDINGS:
- Observation + Evidence + Impact + Category

TREND ANALYSIS:
- Key trends

BUSINESS INSIGHTS:
- Key insights

RISKS AND OPPORTUNITIES:
- Risk / Opportunity

RECOMMENDATIONS:
- Actions

Rules:
- Short and crisp
- No paragraphs
"""

    try:
        response = client.models.generate_content(
            model=MODEL,
            contents=[
                prompt,
                types.Part.from_bytes(data=image_bytes, mime_type="image/png")
            ],
        )
        return response.text
    except Exception as e:
        st.error(f"Vision Error: {e}")
        return "Image analysis failed"

# -----------------------------
# DOCUMENTATION AGENT
# -----------------------------
def documentation_agent(text, vision):

    prompt = f"""
You are a Senior Business Consultant.

Create final dashboard report.

Use bullet points only.

Sections:

EXECUTIVE SUMMARY:
- Points

KPI ANALYSIS:
- Points

TREND ANALYSIS:
- Points

BUSINESS INSIGHTS:
- Points

RISKS & OPPORTUNITIES:
- Points

RECOMMENDATIONS:
- Points

INPUT:

TEXT:
{text}

VISION:
{vision}
"""
    return ask_gemini(prompt)

# -----------------------------
# PDF GENERATION
# -----------------------------
def save_pdf(content):

    filename = f"history/report_{datetime.datetime.now().strftime('%Y%m%d%H%M%S')}.pdf"
    c = canvas.Canvas(filename, pagesize=letter)

    width, height = letter
    x_margin = 40
    y = height - 50
    line_height = 16

    # Title
    c.setFont("Helvetica-Bold", 16)
    c.drawString(40, y, "Qlik Dashboard Report")
    y -= 30

    lines = content.split("\n")

    for line in lines:

        if line.strip() == "":
            y -= 6
            continue

        if line.isupper():
            c.setFont("Helvetica-Bold", 12)
        else:
            c.setFont("Helvetica", 10)

        if line.strip().startswith("-"):
            line = "• " + line.strip()[1:].strip()

        wrapped_lines = wrap(line, 90)

        for wline in wrapped_lines:
            if y < 40:
                c.showPage()
                y = height - 50

            c.drawString(x_margin, y, wline)
            y -= line_height

    c.save()
    return filename

# -----------------------------
# INPUT UI
# -----------------------------
# -----------------------------
# INPUT UI
# -----------------------------
tab1, tab2 = st.tabs(["Text Input", "Screenshot Input"])

with tab1:
    qlik_text = st.text_area("Paste Qlik Input", height=250)

with tab2:
    uploaded_files = st.file_uploader(
        "Upload Screenshot(s)",
        type=["png", "jpg", "jpeg"],
        accept_multiple_files=True
    )

    # ✅ Preview multiple images
    if uploaded_files:
        for file in uploaded_files:
            st.image(file, caption=file.name)

# -----------------------------
# RUN
# -----------------------------
if st.button("Run AI Analysis"):

    if not qlik_text and not uploaded_files:
        st.warning("Provide text or image")
        st.stop()

    with st.spinner("Analyzing..."):

        all_vision_outputs = []

        # ✅ MULTI IMAGE HANDLING
        if uploaded_files:
            for file in uploaded_files:
                vision_output = analyze_image(file.read())
                all_vision_outputs.append(f"--- {file.name} ---\n{vision_output}")

        # ✅ Combine all outputs
        combined_vision = "\n\n".join(all_vision_outputs) if all_vision_outputs else "No image provided"

        # ✅ Final doc
        final_doc = documentation_agent(qlik_text, combined_vision)

        # ✅ Save context for chatbot
        st.session_state["context"] = f"""
VISION:
{combined_vision}

REPORT:
{final_doc}
"""

    st.success("Analysis Complete")

    # ✅ RENAMED TABS
    tabA, tabB = st.tabs(["Key Points", "Deep Analysis"])

    with tabA:
        st.markdown(final_doc)
        pdf_path = save_pdf(final_doc)

        with open(pdf_path, "rb") as f:
            st.download_button("Download PDF", f)

    with tabB:
        st.write(combined_vision)


# -----------------------------
# CHATBOT
# -----------------------------

# -----------------------------
# SIDEBAR CHATBOT
# -----------------------------
st.sidebar.info("Run analysis first, then ask questions.")
st.sidebar.markdown("## Chat with Dashboard")

# Initialize chat memory
if "messages" not in st.session_state:
    st.session_state.messages = []

# Show previous messages (latest at bottom)
for msg in st.session_state.messages:
    with st.sidebar.chat_message(msg["role"]):
        st.write(msg["content"])

# Chat input in sidebar
user_input = st.sidebar.chat_input("Ask a question...")

if user_input:

    # Save user message
    st.session_state.messages.append({
        "role": "user",
        "content": user_input
    })

    with st.sidebar.chat_message("user"):
        st.write(user_input)

    # Generate response using context
    prompt = f"""
You are a Senior Business Consultant.

Answer the question based on dashboard analysis.

CONTEXT:
{st.session_state.get("context", "No context available")}

QUESTION:
{user_input}

Rules:
- Answer in bullet points
- Keep it short
- Do NOT guess
- If not available, say "Not enough data"
"""

    response = ask_gemini(prompt)

    # Show assistant response
    with st.sidebar.chat_message("assistant"):
        st.write(response)

    # Save response
    st.session_state.messages.append({
        "role": "assistant",
        "content": response
    })
