import os
import fitz  # PyMuPDF for PDF parsing
import tempfile
from typing_extensions import TypedDict
from dotenv import load_dotenv

# Load environment variables FIRST
load_dotenv()

# Set LangChain environment variables to prevent attribute errors
os.environ.setdefault("LANGCHAIN_TRACING_V2", "false")
os.environ.setdefault("LANGCHAIN_VERBOSE", "false")

# Now import LangChain components
from langgraph.graph import StateGraph, END
from langchain_google_genai import ChatGoogleGenerativeAI
from reportlab.lib.pagesizes import letter
from reportlab.pdfgen import canvas


# ✅ Define the state as TypedDict (LangGraph requires this)
class ResumeState(TypedDict):
    resume_path: str
    resume_text: str
    enhanced_resume: str
    feedback: str
    formatted_pdf_path: str
    detected_roles: str 

# Initialize Gemini using LangChain wrapper (lazy initialization)
def get_llm():
    """Lazy initialization of LLM to avoid startup errors."""
    return ChatGoogleGenerativeAI(
        model="gemini-flash-latest",
        google_api_key=os.getenv("GOOGLE_API_KEY"),
        temperature=0.7,
        convert_system_message_to_human=True
    )


# 🧩 Agent 1: Resume Reader
def read_resume(state: ResumeState) -> dict:
    resume_path = state.get("resume_path")
    if not resume_path:
        return {"resume_text": "❌ Error: No resume path provided"}

    text = ""
    urls = []

    try:
        with fitz.open(resume_path) as doc:
            for page in doc:
                text += page.get_text()

                # Extract links
                for link in page.get_links():
                    uri = link.get("uri", None)
                    if uri:
                        urls.append(uri)

        # Append found URLs to resume text
        if urls:
            text += "\n\n--- Extracted Links ---\n"
            text += "\n".join(urls)

        print(f"✅ Extracted {len(text)} characters + {len(urls)} links from resume")

    except Exception as e:
        text = f"⚠️ Error reading resume: {e}"

    return {"resume_text": text}


# ✨ Agent 2: Resume Enhancer
def enhance_resume(state: ResumeState) -> dict:
    """Enhance resume with AI optimization."""
    resume_text = state.get("resume_text", "")
    if not resume_text or resume_text.startswith("❌") or resume_text.startswith("⚠️"):
        return {"enhanced_resume": "❌ Cannot enhance: No valid resume text"}

    prompt = f"""
You are a world-class resume optimization AI trained on:
- ATS scanner systems
- FAANG & Fortune 500 resume patterns
- Recruiter psychology
- STAR achievement writing
- Industry-specific job descriptions

Your goal is to transform the resume below into the **strongest, most competitive, selection-optimized** version possible.

-------------------------
### STRICT INSTRUCTIONS
-------------------------

1️ **Use extremely strong action verbs** (engineered, optimized, automated, architected, deployed, enhanced, developed).

2️ **Convert responsibilities to achievements** with measurable impact using STAR:
- Situation
- Task
- Action
- Result (quantified with numbers such as %, $, time saved, efficiency gained)

3️ **Integrate ATS keywords automatically** based on:
- Skills detected in the resume
- Common job descriptions in similar roles
- Industry standards

4️ **Enhance clarity, reduce fluff, remove weak words**, and ensure crisp, powerful bullet points.

5️ **Never invent personal details, contact info, or academic history.**
Only enhance what is provided.

6️ **Improve the following sections** (rewrite if missing):
- Professional Summary (strong, 3–4 line impact statement)
- Skills (categorized and ATS-optimized)
- Work Experience (achievement-based, quantified)
- Projects (impact-driven, technical, quantified)
- Education
- Certifications (only if present in the input)

7️ Make it:
- Professional
- Modern
- ATS-friendly
- Keyword-dense
- Role-aligned
- Recruiter-approved

8️ **Ensure maximum selection probability** by rewriting:
- vague bullets → concrete, quantified achievements
- generic tasks → high-impact contributions
- raw responsibilities → measurable outcomes
- unclear points → clear, powerful statements

9️ Do NOT include explanations, only output the **enhanced resume text** in clean formatting.

-------------------------
### USER RESUME INPUT
-------------------------
{resume_text}

-------------------------
### OUTPUT FORMAT
-------------------------
Return ONLY the enhanced resume text (no explanations, no extra wording).
"""


    try:
        llm = get_llm()
        response = llm.invoke(prompt)
        enhanced_text = response.content if hasattr(response, "content") else str(response)
        print(f"✅ Enhanced resume ({len(enhanced_text)} characters)")
        return {"enhanced_resume": enhanced_text}
    except Exception as e:
        print(f"❌ Enhancement error: {e}")
        return {"enhanced_resume": f"❌ Error enhancing resume: {e}"}


# 💬 Agent 3: Resume Feedback
def feedback_resume(state: ResumeState) -> dict:
    """Provide constructive feedback on enhanced resume."""
    enhanced_resume = state.get("enhanced_resume", "")
    if not enhanced_resume or enhanced_resume.startswith("❌"):
        return {"feedback": "❌ Cannot provide feedback: No valid enhanced resume"}

    prompt = f"""You are a senior HR specialist reviewing a candidate's resume.

Provide **constructive feedback** on the enhanced resume below. Be concise and structured.

Include:
- ✅ Strengths (2-3 points)
- ⚠️ Weaknesses (2-3 points)
- 💡 Suggested improvements (skills, structure, tone, clarity)
- 🧩 Keyword opportunities for better ATS visibility

Enhanced Resume:
{enhanced_resume}

Provide clear, actionable feedback."""

    try:
        llm = get_llm()
        response = llm.invoke(prompt)
        feedback_text = response.content if hasattr(response, "content") else str(response)
        print(f"✅ Generated feedback ({len(feedback_text)} characters)")
        return {"feedback": feedback_text}
    except Exception as e:
        print(f"❌ Feedback error: {e}")
        return {"feedback": f"❌ Error generating feedback: {e}"}

#  Agent 4: Job Role Detector
def detect_job_role(state: ResumeState) -> dict:
    """Automatically detect the best job roles based on the resume."""
    resume_text = state.get("resume_text", "")
    if not resume_text:
        return {"detected_role": "❌ Unable to detect job role. No resume text found."}

    prompt = f"""
You are a senior Technical Recruiter, Hiring Manager, and AI Talent Analyst with 20+ years of experience.
Your job is to analyze a candidate’s resume and determine the **most accurate job roles** they qualify for.

Be extremely precise, objective, and ATS-aware.

### Analyze the resume deeply:
- Hard skills (ML, Python, Cloud, Backend, etc.)
- Soft skills (leadership, communication)
- Tools & tech (TensorFlow, React, SQL, Kubernetes, etc.)
- Past experience (internships, projects, roles)
- Industry exposure
- Academic background
- Portfolio links (GitHub, LinkedIn, website)
- Quantifiable achievements

### Your task:
Identify the **Top 3 Best-Fit Job Roles** the candidate is suitable for RIGHT NOW.

### For each role include:
1. **Role Title (precise and industry standard)**
2. **Why this role matches**  
   - Skills match  
   - Tools match  
   - Experience match  
   - Project relevance  
   - Industry alignment  
3. **ATS Match Strength:** High / Medium / Low  
4. **Top Missing Skills preventing a higher role** (if any)

### Rules:
- DO NOT invent fake experience.
- Base everything strictly on resume content + extracted links.
- Be objective and recruiter-realistic — recommend roles the candidate can get TODAY.

### Resume Content:
{resume_text}
"""


    try:
        llm = get_llm()
        response = llm.invoke(prompt)
        detected = response.content if hasattr(response, "content") else str(response)

        return {"detected_role": detected}
    except Exception as e:
        return {"detected_role": f"❌ Error detecting job role: {e}"}


#  Agent 5: PDF Formatter
def format_to_pdf(state: ResumeState) -> dict:
    """Convert enhanced resume to a clean, professionally formatted PDF."""
    enhanced_resume = state.get("enhanced_resume", "")
    if not enhanced_resume or enhanced_resume.startswith("❌"):
        return {"formatted_pdf_path": ""}

    try:
        temp_pdf_path = tempfile.NamedTemporaryFile(delete=False, suffix=".pdf").name
        c = canvas.Canvas(temp_pdf_path, pagesize=letter)

        width, height = letter
        y = height - 50

        # Title
        c.setFont("Helvetica-Bold", 18)
        c.drawString(50, y, "Enhanced Resume")
        y -= 30

        c.setFont("Helvetica", 11)

        for line in enhanced_resume.split("\n"):
            if y < 50:
                c.showPage()
                y = height - 50
                c.setFont("Helvetica", 11)

            # Bold Section Headers
            if line.strip().endswith(":") or line.strip().isupper():
                c.setFont("Helvetica-Bold", 12)
            else:
                c.setFont("Helvetica", 11)

            # Word wrap
            words = line.split()
            current = ""
            for w in words:
                if c.stringWidth(current + w, "Helvetica", 11) < (width - 100):
                    current += w + " "
                else:
                    c.drawString(50, y, current)
                    y -= 15
                    current = w + " "

            if current:
                c.drawString(50, y, current)
                y -= 15

        c.save()
        print(f"✅ Smart PDF generated: {temp_pdf_path}")
        return {"formatted_pdf_path": temp_pdf_path}

    except Exception as e:
        print(f"❌ PDF formatting error: {e}")
        return {"formatted_pdf_path": ""}



# 🧩 Build LangGraph pipeline
def create_resume_graph():
    """Create and compile the resume enhancement graph."""
    
    # Create graph with proper type hints
    workflow = StateGraph(ResumeState)

    # Add nodes - node names can't match state keys, so use different names
    workflow.add_node("read_resume", read_resume)
    workflow.add_node("enhance_resume", enhance_resume)
    workflow.add_node("generate_feedback", feedback_resume)
    workflow.add_node("format_pdf", format_to_pdf)

    # Define edges for data flow
    workflow.add_edge("read_resume", "enhance_resume")
    workflow.add_edge("enhance_resume", "generate_feedback")
    workflow.add_edge("generate_feedback", "format_pdf")
    workflow.add_edge("format_pdf", END)

    # Set entry point
    workflow.set_entry_point("read_resume")

    # Compile the graph
    return workflow.compile()


# Create the graph instance
resume_graph = create_resume_graph()