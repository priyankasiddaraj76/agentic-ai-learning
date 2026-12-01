from openinference.instrumentation.google_genai import GoogleGenAIInstrumentor
from src.observability import langfuse

def initialize_instrumentation():
    if not langfuse.auth_check():
        raise RuntimeError("Langfuse authentication failed.")

    GoogleGenAIInstrumentor().instrument()

    print("Gemini instrumentation initialized.")