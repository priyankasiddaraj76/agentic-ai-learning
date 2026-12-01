from dotenv import load_dotenv
from langfuse import get_client

load_dotenv()

langfuse = get_client()

def verify_langfuse():

    if not langfuse.auth_check():
        raise RuntimeError(
            "Langfuse authentication failed. "
            "Check your API keys and base URL."
        )

    print("Langfuse connection successful.")