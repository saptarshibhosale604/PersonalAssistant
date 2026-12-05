"""
Model module.

Manages model factories, configurations, and provider-agnostic instantiations
(Ollama, OpenAI, Gemini, Mistral, Groq, OpenRouter, HuggingFace) extracted
from agent.py.
"""

import os
import logging
from pathlib import Path
from dotenv import load_dotenv

from Log.log_utils import PrintFunctionName

# Provider-agnostic token counting fallback
try:
    import tiktoken
    TIKTOKEN_AVAILABLE = True
except ImportError:
    TIKTOKEN_AVAILABLE = False

# Create a proxy-free HTTP client for cloud APIs that may have proxy issues
def _get_proxy_free_client():
    """Create an httpx client that ignores environment proxy settings."""
    try:
        import httpx
        return httpx.Client(timeout=60, trust_env=False, proxy=None)
    except Exception:
        return None

# Load environment variables if not already loaded
env_path = Path(r"E:\WORK\PROJECT\git\PersonalAssistant\CloudPII\EnvVars\.env")
if env_path.exists():
    load_dotenv(dotenv_path=env_path)
else:
    load_dotenv()

from langchain_ollama.chat_models import ChatOllama
from langchain_openai import ChatOpenAI
from langchain_google_genai import ChatGoogleGenerativeAI
from langchain_huggingface import ChatHuggingFace, HuggingFaceEndpoint
from langchain_mistralai import ChatMistralAI

# Constants
DEFAULT_MAX_TOKENS = 10000
DEFAULT_TEMPERATURE = 0
DEFAULT_MAX_RETRIES = 3


@PrintFunctionName
def BuildLLMForMode(modeLLM: str, tools_callback=None):
    """Factory: return a ChatModel instance for the given mode name.

    Also sets or updates TOOLS list as appropriate if a tools_callback is provided.
    """
    llm = None
    tools = []

    if modeLLM == "local-1b":
        llm = ChatOllama(
            model="llama3.2:1b", streaming=True, max_tokens=DEFAULT_MAX_TOKENS,
            temperature=DEFAULT_TEMPERATURE, max_retries=DEFAULT_MAX_RETRIES,
        )
        tools = []

    elif modeLLM == "local-3b":
        llm = ChatOllama(
            model="llama3.2", streaming=True, max_tokens=DEFAULT_MAX_TOKENS,
            temperature=DEFAULT_TEMPERATURE, max_retries=DEFAULT_MAX_RETRIES,
        )
        if tools_callback:
            tools = tools_callback("get")

    elif modeLLM == "local-4b-no-tools":
        llm = ChatOllama(
            model="qwen3.5:4b", streaming=True, max_tokens=DEFAULT_MAX_TOKENS,
            temperature=DEFAULT_TEMPERATURE, max_retries=DEFAULT_MAX_RETRIES, reasoning=False,
        )
        tools = []

    elif modeLLM == "local-4b":
        llm = ChatOllama(
            model="qwen3.5:4b", streaming=True, max_tokens=DEFAULT_MAX_TOKENS,
            temperature=DEFAULT_TEMPERATURE, max_retries=DEFAULT_MAX_RETRIES, reasoning=False,
        )
        if tools_callback:
            tools = tools_callback("get")

    elif modeLLM == "local-7b-raw":
        llm = ChatOllama(
            model="llama2-uncensored:7b", streaming=True, max_tokens=DEFAULT_MAX_TOKENS,
            temperature=DEFAULT_TEMPERATURE, max_retries=DEFAULT_MAX_RETRIES,
        )
        if tools_callback:
            tools = tools_callback("get")

    elif modeLLM == "local-7b-vision":
        llm = ChatOllama(
            model="llava:7b", streaming=True, max_tokens=DEFAULT_MAX_TOKENS,
            temperature=DEFAULT_TEMPERATURE, max_retries=DEFAULT_MAX_RETRIES,
        )
        if tools_callback:
            tools = tools_callback("get")

    elif modeLLM == "globalChatgpt01":
        llm = ChatOpenAI(
            model="gpt-5.5", streaming=False, max_tokens=DEFAULT_MAX_TOKENS,
            temperature=DEFAULT_TEMPERATURE, max_retries=DEFAULT_MAX_RETRIES,
            http_client=_get_proxy_free_client(),
        )
        if tools_callback:
            tools = tools_callback("get")

    elif modeLLM == "globalChatgpt02":
        llm = ChatOpenAI(
            model="gpt-5.4", streaming=False, max_tokens=DEFAULT_MAX_TOKENS,
            temperature=DEFAULT_TEMPERATURE, max_retries=DEFAULT_MAX_RETRIES,
            http_client=_get_proxy_free_client(),
        )
        if tools_callback:
            tools = tools_callback("get")

    elif modeLLM == "globalGemini01":
        llm = ChatGoogleGenerativeAI(
            model="gemini-3.6-flash", max_tokens=DEFAULT_MAX_TOKENS,
            temperature=DEFAULT_TEMPERATURE, max_retries=DEFAULT_MAX_RETRIES,
        )
        if tools_callback:
            tools = tools_callback("get")

    elif modeLLM == "globalGemini02":
        llm = ChatGoogleGenerativeAI(
            model="gemini-3.5-flash-lite", max_tokens=DEFAULT_MAX_TOKENS,
            max_retries=DEFAULT_MAX_RETRIES,
        )
        if tools_callback:
            tools = tools_callback("get")

    elif modeLLM == "globalGemini03":
        llm = ChatGoogleGenerativeAI(
            model="gemini-3.5-flash", max_tokens=DEFAULT_MAX_TOKENS,
            max_retries=DEFAULT_MAX_RETRIES,
        )
        if tools_callback:
            tools = tools_callback("get")

    elif modeLLM == "globalMistral01":
        llm = ChatMistralAI(
            model="labs-leanstral-2603",
            max_tokens=DEFAULT_MAX_TOKENS,
            temperature=DEFAULT_TEMPERATURE, max_retries=DEFAULT_MAX_RETRIES,
        )
        if tools_callback:
            tools = tools_callback("get")

    elif modeLLM == "globalMistral02":
        llm = ChatMistralAI(
            model="ministral-8b-latest",
            max_tokens=DEFAULT_MAX_TOKENS,
            temperature=DEFAULT_TEMPERATURE, max_retries=DEFAULT_MAX_RETRIES,
        )
        if tools_callback:
            tools = tools_callback("get")

    elif modeLLM == "globalGroq01":
        llm = ChatOpenAI(
            model="openai/gpt-oss-120b", base_url="https://api.groq.com/openai/v1",
            streaming=False,
            max_tokens=DEFAULT_MAX_TOKENS, temperature=DEFAULT_TEMPERATURE,
            max_retries=DEFAULT_MAX_RETRIES,
            http_client=_get_proxy_free_client(),
        )
        if tools_callback:
            tools = tools_callback("get")

    elif modeLLM == "globalGroq02":
        llm = ChatOpenAI(
            model="qwen/qwen3.8-27b", base_url="https://api.groq.com/openai/v1",
            streaming=False,
            max_tokens=DEFAULT_MAX_TOKENS, temperature=DEFAULT_TEMPERATURE,
            max_retries=DEFAULT_MAX_RETRIES,
            http_client=_get_proxy_free_client(),
        )
        if tools_callback:
            tools = tools_callback("get")

    elif modeLLM == "globalOpenRouter01":
        llm = ChatOpenAI(
            model="nvidia/nemotron-3-ultra-550b-a55b:free", base_url="https://openrouter.ai/api/v1",
            streaming=False,
            max_tokens=DEFAULT_MAX_TOKENS, temperature=DEFAULT_TEMPERATURE,
            max_retries=DEFAULT_MAX_RETRIES,
            http_client=_get_proxy_free_client(),
        )
        if tools_callback:
            tools = tools_callback("get")

    elif modeLLM == "globalOpenRouter02":
        llm = ChatOpenAI(
            model="nvidia/nemotron-3.5-lightning:free", base_url="https://openrouter.ai/api/v1",
            streaming=False,
            max_tokens=DEFAULT_MAX_TOKENS, temperature=DEFAULT_TEMPERATURE,
            max_retries=DEFAULT_MAX_RETRIES,
            http_client=_get_proxy_free_client(),
        )
        if tools_callback:
            tools = tools_callback("get")

    else:
        logging.warning(f"Unknown mode-llm '{modeLLM}'; keeping default.")
        if tools_callback:
            tools = tools_callback("get")

    return llm, tools
