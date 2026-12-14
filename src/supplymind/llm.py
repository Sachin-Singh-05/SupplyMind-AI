import os

from functools import lru_cache

from dotenv import load_dotenv
from langchain_groq import ChatGroq


# ============================================================
# LOAD ENVIRONMENT VARIABLES
# ============================================================

load_dotenv()


# ============================================================
# ENVIRONMENT CONFIGURATION
# ============================================================

def get_env_int(name: str, default: int) -> int:

    value = os.getenv(name, str(default))

    try:
        result = int(value)

        if result <= 0:
            raise ValueError

        return result

    except ValueError:

        raise ValueError(
            f"{name} must be a positive integer."
        )


# ============================================================
# INITIALIZE LLM
# ============================================================

@lru_cache(maxsize=1)
def get_llm():

    # --------------------------------------------------------
    # API KEY
    # --------------------------------------------------------

    api_key = os.getenv("GROQ_API_KEY")

    if not api_key:

        raise ValueError(
            "GROQ_API_KEY not found. Check your .env file."
        )

    # --------------------------------------------------------
    # MODEL CONFIGURATION
    # --------------------------------------------------------

    model_name = os.getenv(
        "GROQ_MODEL",
        "openai/gpt-oss-20b"
    )

    max_tokens = get_env_int(
        "GROQ_MAX_TOKENS",
        800
    )

    max_retries = get_env_int(
        "GROQ_MAX_RETRIES",
        4
    )

    timeout = get_env_int(
        "GROQ_TIMEOUT",
        60
    )

    # --------------------------------------------------------
    # CHATGROQ INITIALIZATION
    # --------------------------------------------------------

    llm = ChatGroq(

        model=model_name,

        api_key=api_key,

        temperature=0,

        max_tokens=max_tokens,

        max_retries=max_retries,

        timeout=timeout

    )

    print(
        f"[LLM] Initialized model: {model_name}"
    )

    print(
        f"[LLM] Maximum output tokens: {max_tokens}"
    )

    print(
        f"[LLM] Maximum retries: {max_retries}"
    )

    return llm