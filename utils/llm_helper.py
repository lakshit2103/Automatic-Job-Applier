import os
from langchain_google_genai import ChatGoogleGenerativeAI

def get_llm(model_name=None, temperature=0.3):
    """Return a configured Gemini LLM client."""
    model = model_name or os.getenv("GEMINI_MODEL", "gemini-flash-latest")
    return ChatGoogleGenerativeAI(model=model, temperature=temperature)
