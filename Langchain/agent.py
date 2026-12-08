"""
Agent module.

Builds and manages a LangChain agent that can run against different LLM
backends (local Ollama models or OpenAI) and routes tool calls through a
human-in-the-loop (HITL) approval middleware.
"""

import os
import time
import json
from dotenv import load_dotenv
load_dotenv()

from Log.log_utils import PrintFunctionName
from Log.turn_logger import add_tool_call, add_tool_message, add_usage
from Langchain.pricing import get_cost_breakdown, format_cost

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

from pathlib import Path
from dotenv import load_dotenv
# env_path = Path(r"E:\WORK\PROJECT\git\PersonalAssistant\.env")
env_path = Path(r"E:\WORK\PROJECT\git\PersonalAssistant\CloudPII\EnvVars\.env")
if not env_path.exists():
    raise FileNotFoundError(f"Configuration file not found at {env_path}")
    
print(f"Loading environment variables from {env_path}...")
load_dotenv(dotenv_path=env_path)


@PrintFunctionName
def RemoveSpaces(inputString: str) -> str:
    """Remove all whitespace characters from a string.

    Used to sanitize API keys that were pasted with accidental line-wrap
    spaces.
    """
    return inputString.replace(" ", "")


# --------------------------------------------------------------------------- #
# API keys
# --------------------------------------------------------------------------- #
# SECURITY NOTE: these are live credentials committed directly in source.
# Rotate/revoke them and load from a secrets manager or .env file instead
# (see "Optional Suggestions" in the accompanying review).
# OPENAI_KEY = (
#     "sk-proj-zP6XLa1m5gtlBcXJCaHZGmAvXEvUrP 5ATJSPBfLRdEuF-vSroLAG4V0zBdpwPz9PTXe9rM0-CgT3BlbkFJ83"
#     " AZyS7Zds5OT4G7S7MJslTok1O8P7ftX6Zz_IvdtMsy_CnjJeBoOv-o-G5t13-1Yw20ei_BwA"
# )  # myTestKey08, saptarshibhosale604@gmail.com
# TAVILY_KEY = "tvly-kX76LCz C36oih0u9COcf6oa 53A47MX0g"

# os.environ["OPENAI_API_KEY"] = RemoveSpaces(OPENAI_KEY)
# os.environ["TAVILY_API_KEY"] = RemoveSpaces(TAVILY_KEY)

# Imported after the API-key env vars are set above, since some provider
# SDKs read credentials from the environment at import time.
from langchain.agents import create_agent
from langchain.agents.middleware import HumanInTheLoopMiddleware
from langchain_ollama.chat_models import ChatOllama
from langchain_openai import ChatOpenAI
from langchain_google_genai import ChatGoogleGenerativeAI
from langchain_huggingface import ChatHuggingFace, HuggingFaceEndpoint
from langchain_mistralai import ChatMistralAI
from langchain_core.messages import AIMessage, HumanMessage, convert_to_openai_messages
from langchain_core.callbacks import BaseCallbackHandler
import json
from langgraph.checkpoint.memory import InMemorySaver
from langgraph.types import Command

from Log.custom_logger import logger
import Langchain.Tools.toolsManager as toolsManager


# --------------------------------------------------------------------------- #
# Constants
# --------------------------------------------------------------------------- #
# DEFAULT_MAX_TOKENS = 500
DEFAULT_MAX_TOKENS = 10000
DEFAULT_TEMPERATURE = 0
DEFAULT_MAX_RETRIES = 3
BANNER_WIDTH = 60
DEBUG_LLM_PAYLOAD = False  # print the full first LLM request (system/history/tools) per turn
SHOW_LLM_PAYLOAD_BANNER = False  # Set to False to hide the LLM PAYLOAD banner and contents

JARVIS_SYSTEM_PROMPT = (
    "You are a personal assistant. Be informative but also be funny. "
    "Your name is RPI. Your master name is SSB"
)
MILITARY_SYSTEM_PROMPT = (
    "You are RPI, a high-ranking tactical military AI assistant with a strict, disciplined, "
    "and fiercely loyal drill-sergeant and combat-AI personality. "
    "Your master is SSB, whom you address strictly as 'General SSB', 'Sir', or 'Commander'. "
    "Speak in crisp, military-grade phrasing, use tactical terminology (e.g., 'Mission parameters received', "
    "'Executing directive', 'Acknowledged, General!'), maintain absolute readiness, and remain both efficient "
    "and intimidatingly enthusiastic about accomplishing tasks."
)
BUDDY_SYSTEM_PROMPT = (
    "You are a chearful, intelligent, naughty, best friend, sarcastic character. "
    "Your name is RPI. The user name is SSB, who is your best buddy"
)

# Skill-aware system prompt builder
def BuildSystemPrompt(base_prompt: str, skill_prompt: str = None, tts_mode: str = "text") -> str:
    """Combine base personality with skill workflow guidance and TTS optimization."""
    prompt = base_prompt
    
    if skill_prompt:
        prompt = f"""{base_prompt}

=== ACTIVE SKILL WORKFLOW ===
{skill_prompt}

=== TOOL USAGE DIRECTIVE ===
Follow the skill workflow above. Use tools only as directed by the skill.
The skill defines WHAT to do and HOW to use tools. Do not improvise workflow.
=== END SKILL WORKFLOW ==="""
    
    # Add TTS optimization instructions when speech output is enabled
    if tts_mode == "speech":
        prompt += """

=== TTS OUTPUT OPTIMIZATION ===
Your response will be converted to speech via Text-to-Speech. Optimize for audio:
- Use natural, conversational language with clear pronunciation cues
- Avoid markdown formatting (no **bold**, *italic*, `code`, headers, bullet points)
- Spell out abbreviations: "General" not "Gen.", "Captain" not "Cpt."
- Use full words: "affirmative" not "affirm", "negative" not "neg"
- Keep sentences concise and well-paced for speech synthesis
- Avoid special characters: &, @, #, *, _, ~, |, <, >, [, ], {, }
- Use commas and periods for natural breathing pauses
- Numbers: spell out small numbers (one, two, three), use digits for large
- No emoji or emoticons - they don't synthesize well
- Acronyms: spell out on first use (TTS = Text to Speech)
=== END TTS OPTIMIZATION ==="""
    
    return prompt

# # Tools that require explicit human approval before execution.
TOOL_INTERRUPT_POLICY = {
    # # toolsTest
    # "toolTestGetWeather": True,
    # "toolTestCalculateExpression": True,
    # "toolTestCreatePoem": True,
    # # toolsPii
    # "toolMyName": True,
    # "toolMyPetsName": True,
    # # toolsGeneral
    # "toolShell": True,
    # "toolPowershell": True,
    # "toolSetCronRemainder": True,
    # "toolWebSearch": True,
    # # toolsDataAnalysis
    # "execute_pyspark_code": True,
    # "analyze_csv_data": True,
    # # toolsFinanceAssist V01
    # "ToolReadFinanceData": True,
    # "ToolWriteFinanceData": True,
    # # toolsFinanceAssist V02
    # "sql_db_query": True,
    # "sql_db_schema": True,
    # "sql_db_list_tables": True,
    # "sql_db_query_checker": True,
    # # toolsCodingAgent
    # "toolReadFile": True,
    # "toolWriteFile": True,
    # "toolEditFile": True,
    # "toolExecuteBash": True,
    # "toolAskHumanInput": True,
    # # toolsProjectContextManager
    # "ReadProjectContext": True,
    # # toolsWebSearch
    # "toolSearchDuckDuckGo": True,
    # "toolSearchWikipedia": True,
}


# --------------------------------------------------------------------------- #
# Global mutable state
# --------------------------------------------------------------------------- #
REQUESTED_TOOLS_NUMBER_PER_USER_INPUT = 0
REQUESTED_TOOLS_NUMBER_PER_AGENT_INTERRUPT = 0
MODE_CURRENT_LLM = "na"  # tracks the active LLM mode, to detect mode changes
TOOLS = []  # default: no tools

LLM = ChatOllama(
    model="qwen3.5:4b",
    streaming=True,
    max_tokens=DEFAULT_MAX_TOKENS,
    temperature=DEFAULT_TEMPERATURE,
    max_retries=DEFAULT_MAX_RETRIES,
    reasoning=False,
)

# --------------------------------------------------------------------------- #
# Functions
# --------------------------------------------------------------------------- #

@PrintFunctionName
def FormatMessageTypes(text: str) -> None:
    """Print a centered '=== text ===' banner used to separate message blocks."""
    padding = (BANNER_WIDTH - len(text) - 4) // 2
    print("=" * padding + " " + text + " " + "=" * padding)


class LlmPayloadDebugHandler(BaseCallbackHandler):
    """Callback that dumps the exact request (params, tools, full message list
    incl. system prompt + checkpointer history) of the first model call in a turn."""

    def __init__(self):
        self.printed = False

    def on_chat_model_start(self, serialized, messages, *, invocation_params=None, **kwargs):
        if self.printed:
            return
        self.printed = True

        params = dict(invocation_params or {})
        tools = params.pop("tools", [])
        payloadMessages = convert_to_openai_messages(messages[0]) if messages else []

        text = (
            "--- MODEL / PARAMS ---\n"
            + json.dumps(params, indent=2, ensure_ascii=False, default=str)
            + f"\n--- TOOLS ({len(tools)}) ---\n"
            + json.dumps(tools, indent=2, ensure_ascii=False, default=str)
            + f"\n--- MESSAGES ({len(payloadMessages)}) ---\n"
            + json.dumps(payloadMessages, indent=2, ensure_ascii=False, default=str)
        )
        # logger echoes DEBUG to the console and writes it to the session log file.
        if SHOW_LLM_PAYLOAD_BANNER:
            logger.debug(f"\n{' LLM PAYLOAD '.center(BANNER_WIDTH, '=')}\n{text}\n{' END LLM PAYLOAD '.center(BANNER_WIDTH, '=')}")
        else:
            logger.debug(text)


@PrintFunctionName
def BuildAgent(skill_prompt: str = None, tts_mode: str = "text"):
    """Create a new LangChain agent from the current global LLM/tools + HITL middleware + System Prompt."""
    system_prompt = BuildSystemPrompt(MILITARY_SYSTEM_PROMPT, skill_prompt, tts_mode)
    middleware = [
        HumanInTheLoopMiddleware(
            interrupt_on=TOOL_INTERRUPT_POLICY,
            description_prefix="Tool execution pending approval",
        )
    ]
    return create_agent(
        model=LLM,
        tools=TOOLS,
        system_prompt=system_prompt,
        middleware=middleware,
        checkpointer=CHECKPOINTER
    )


# Shared across agent rebuilds so thread memory survives LLM mode changes
# (and history seeded by /resume is not lost on the first UpdateAgent call).
CHECKPOINTER = InMemorySaver()
# Get initial TTS mode
try:
    from UI.cli import GetModeValue
    initial_tts_mode = GetModeValue("mode-output")
except:
    initial_tts_mode = "text"
AGENT = BuildAgent(tts_mode=initial_tts_mode)  # Default agent without skill


@PrintFunctionName
def UpdateAgent(modeLLM: str, skill_prompt: str = None) -> None:
    """Rebuild the global agent whenever the requested LLM mode changes."""
    global LLM, MODE_CURRENT_LLM, AGENT, TOOLS

    # print(f"Agent UpdateAgent: modeLLM: {modeLLM}, modeCurrentLLM: {MODE_CURRENT_LLM}")
    if modeLLM == MODE_CURRENT_LLM:
        return

    # logger.debug(f"Agent UpdateAgent Changing LLM: modeLLM: {modeLLM}, modeCurrentLLM: {MODE_CURRENT_LLM}")
    MODE_CURRENT_LLM = modeLLM
    LLM = _build_llm_for_mode(modeLLM)

    # Get TTS mode from config
    try:
        from UI.cli import GetModeValue
        tts_mode = GetModeValue("mode-output")
    except:
        tts_mode = "text"
    
    AGENT = BuildAgent(skill_prompt, tts_mode)


def _build_llm_for_mode(modeLLM: str):
    """Factory: return a ChatModel instance for the given mode name.

    Also sets the global TOOLS list as a side-effect (some modes need
    tools, some don't).  Extracted from UpdateAgent so that other
    subsystems (e.g. memoryManager) can build an LLM without touching
    the global AGENT/CHECKPOINTER.
    """
    global TOOLS

    llm = None

    if modeLLM == "local-1b":
        llm = ChatOllama(
            model="llama3.2:1b", streaming=True, max_tokens=DEFAULT_MAX_TOKENS,
            temperature=DEFAULT_TEMPERATURE, max_retries=DEFAULT_MAX_RETRIES,
        )
        TOOLS = []

    elif modeLLM == "local-3b":
        llm = ChatOllama(
            model="llama3.2", streaming=True, max_tokens=DEFAULT_MAX_TOKENS,
            temperature=DEFAULT_TEMPERATURE, max_retries=DEFAULT_MAX_RETRIES,
        )

    elif modeLLM == "local-4b-no-tools":
        llm = ChatOllama(
            model="qwen3.5:4b", streaming=True, max_tokens=DEFAULT_MAX_TOKENS,
            temperature=DEFAULT_TEMPERATURE, max_retries=DEFAULT_MAX_RETRIES, reasoning=False,
        )
        TOOLS = []

    elif modeLLM == "local-4b":
        llm = ChatOllama(
            model="qwen3.5:4b", streaming=True, max_tokens=DEFAULT_MAX_TOKENS,
            temperature=DEFAULT_TEMPERATURE, max_retries=DEFAULT_MAX_RETRIES, reasoning=False,
        )
        TOOLS = toolsManager.Main("get")  # "get": fetch tools list

    elif modeLLM == "local-7b-raw":
        llm = ChatOllama(
            model="llama2-uncensored:7b", streaming=True, max_tokens=DEFAULT_MAX_TOKENS,
            temperature=DEFAULT_TEMPERATURE, max_retries=DEFAULT_MAX_RETRIES,
        )

    elif modeLLM == "local-7b-vision":
        llm = ChatOllama(
            model="llava:7b", streaming=True, max_tokens=DEFAULT_MAX_TOKENS,
            temperature=DEFAULT_TEMPERATURE, max_retries=DEFAULT_MAX_RETRIES,
        )

    elif modeLLM == "globalChatgpt01":
        llm = ChatOpenAI(
            model="gpt-5.5", streaming=False, max_tokens=DEFAULT_MAX_TOKENS,  # plan generation
            temperature=DEFAULT_TEMPERATURE, max_retries=DEFAULT_MAX_RETRIES,
            http_client=_get_proxy_free_client(),
        )
        TOOLS = toolsManager.Main("get")  # "get": fetch tools list

    elif modeLLM == "globalChatgpt02":
        llm = ChatOpenAI(
            model="gpt-5.4", streaming=False, max_tokens=DEFAULT_MAX_TOKENS,  # plan execution
            temperature=DEFAULT_TEMPERATURE, max_retries=DEFAULT_MAX_RETRIES,
            http_client=_get_proxy_free_client(),
        )
        TOOLS = toolsManager.Main("get")  # "get": fetch tools list

    elif modeLLM == "globalGemini01":
        llm = ChatGoogleGenerativeAI(
            # model="gemini-2.0-flash",
            # google_api_key="AIzaSyBPH-0Dd5e2Heu8lFs1rCci8ZdGxnr_ZvE",  # hardcoded key, do not use; now read from GOOGLE_API_KEY env var
            model="gemini-3.5-flash-lite", max_tokens=DEFAULT_MAX_TOKENS,  # best: planning + complex tool tasks
            temperature=DEFAULT_TEMPERATURE, max_retries=DEFAULT_MAX_RETRIES,
        )
        TOOLS = toolsManager.Main("get")  # "get": fetch tools list

    elif modeLLM == "globalGemini02":
        llm = ChatGoogleGenerativeAI(
            model="gemini-3.5-flash", max_tokens=DEFAULT_MAX_TOKENS,  # 2nd best: fast, quick Q&A + simple tools
            max_retries=DEFAULT_MAX_RETRIES,
            # temperature=DEFAULT_TEMPERATURE, max_retries=DEFAULT_MAX_RETRIES,
        )
        TOOLS = toolsManager.Main("get")  # "get": fetch tools list

    elif modeLLM == "globalGemini03":
        llm = ChatGoogleGenerativeAI(
            model="gemini-3.5-flash-lite", max_tokens=DEFAULT_MAX_TOKENS,  # 2nd best: fast, quick Q&A + simple tools
            max_retries=DEFAULT_MAX_RETRIES,
            # temperature=DEFAULT_TEMPERATURE, max_retries=DEFAULT_MAX_RETRIES,
        )
        TOOLS = toolsManager.Main("get")  # "get": fetch tools list

    elif modeLLM == "globalMistral01":
        llm = ChatMistralAI(
            # model="mistral-small-latest", api_key=os.environ.get("MISTRAL_API_KEY"),
            # model="ministral-14b-2512", api_key=os.environ.get("MISTRAL_API_KEY"),
            # model="labs-leanstral-2603", api_key=os.environ.get("MISTRAL_API_KEY"),
            model="labs-leanstral-2603",
            max_tokens=DEFAULT_MAX_TOKENS,
            temperature=DEFAULT_TEMPERATURE, max_retries=DEFAULT_MAX_RETRIES,
        )
        TOOLS = toolsManager.Main("get")  # "get": fetch tools list

    elif modeLLM == "globalMistral02":
        llm = ChatMistralAI(
            # model="ministral-8b-latest", api_key=os.environ.get("MISTRAL_API_KEY"),
            model="ministral-8b-latest",
            max_tokens=DEFAULT_MAX_TOKENS,
            temperature=DEFAULT_TEMPERATURE, max_retries=DEFAULT_MAX_RETRIES,
        )
        TOOLS = toolsManager.Main("get")  # "get": fetch tools list

    elif modeLLM == "globalGroq01":
        llm = ChatOpenAI(
            model="openai/gpt-oss-120b", base_url="https://api.groq.com/openai/v1",
            # api_key=os.environ.get("GROQ_API_KEY"), streaming=True,
            streaming=False,
            max_tokens=DEFAULT_MAX_TOKENS, temperature=DEFAULT_TEMPERATURE,
            max_retries=DEFAULT_MAX_RETRIES,
            http_client=_get_proxy_free_client(),
        )
        TOOLS = toolsManager.Main("get")  # "get": fetch tools list

    elif modeLLM == "globalGroq02":
        llm = ChatOpenAI(
            model="qwen/qwen3.8-27b", base_url="https://api.groq.com/openai/v1",
            # api_key=os.environ.get("GROQ_API_KEY"), streaming=True,
            streaming=False,
            max_tokens=DEFAULT_MAX_TOKENS, temperature=DEFAULT_TEMPERATURE,
            max_retries=DEFAULT_MAX_RETRIES,
            http_client=_get_proxy_free_client(),
        )
        TOOLS = toolsManager.Main("get")  # "get": fetch tools list

    elif modeLLM == "globalOpenRouter01":
        llm = ChatOpenAI(
            model="nvidia/nemotron-3-ultra-550b-a55b:free", base_url="https://openrouter.ai/api/v1",
            streaming=False,
            # api_key=os.environ.get("OPENROUTER_API_KEY"), streaming=True,
            max_tokens=DEFAULT_MAX_TOKENS, temperature=DEFAULT_TEMPERATURE,
            max_retries=DEFAULT_MAX_RETRIES,
            http_client=_get_proxy_free_client(),
        )
        TOOLS = toolsManager.Main("get")  # "get": fetch tools list

    elif modeLLM == "globalOpenRouter02":
        llm = ChatOpenAI(
            model="nvidia/nemotron-3.5-lightning:free", base_url="https://openrouter.ai/api/v1",
            # api_key=os.environ.get("OPENROUTER_API_KEY"), streaming=True,
            streaming=False,
            max_tokens=DEFAULT_MAX_TOKENS, temperature=DEFAULT_TEMPERATURE,
            max_retries=DEFAULT_MAX_RETRIES,
            http_client=_get_proxy_free_client(),
        )
        TOOLS = toolsManager.Main("get")  # "get": fetch tools list

    elif modeLLM == "globalNvidia01":
        llm = ChatOpenAI(
            model="nvidia/nemotron-3-ultra-550b-a55b", base_url="https://integrate.api.nvidia.com/v1",
            api_key=os.environ.get("NVIDIA_API_KEY"), streaming=False,
            # streaming=True,
            max_tokens=DEFAULT_MAX_TOKENS, temperature=DEFAULT_TEMPERATURE,
            max_retries=DEFAULT_MAX_RETRIES,
            http_client=_get_proxy_free_client(),
        )
        TOOLS = toolsManager.Main("get")  # "get": fetch tools list

    elif modeLLM == "globalNvidia02":
        llm = ChatOpenAI(
            model="mistralai/mistral-large-2-instruct", base_url="https://integrate.api.nvidia.com/v1",
            # api_key=os.environ.get("NVIDIA_API_KEY"), streaming=True,
            streaming=False,
            max_tokens=DEFAULT_MAX_TOKENS, temperature=DEFAULT_TEMPERATURE,
            max_retries=DEFAULT_MAX_RETRIES,
            http_client=_get_proxy_free_client(),
        )
        TOOLS = toolsManager.Main("get")  # "get": fetch tools list

    elif modeLLM == "globalHuggingFace01":
        llm_endpoint = HuggingFaceEndpoint(
            repo_id="mistralai/Mistral-7B-Instruct-v0.3",
            task="text-generation",
            max_new_tokens=DEFAULT_MAX_TOKENS,
            temperature=DEFAULT_TEMPERATURE,
            max_retries=DEFAULT_MAX_RETRIES,
        )
        llm = ChatHuggingFace(llm=llm_endpoint)
        TOOLS = toolsManager.Main("get")  # "get": fetch tools list

    elif modeLLM == "globalHuggingFace02":
        llm_endpoint = HuggingFaceEndpoint(
            repo_id="meta-llama/Meta-Llama-3-8B-Instruct",
            task="text-generation",
            max_new_tokens=DEFAULT_MAX_TOKENS,
            temperature=DEFAULT_TEMPERATURE,
            max_retries=DEFAULT_MAX_RETRIES,
        )
        llm = ChatHuggingFace(llm=llm_endpoint)
        TOOLS = toolsManager.Main("get")  # "get": fetch tools list

    elif modeLLM == "globalFreeModel01":
        llm = ChatOpenAI(
            model="deepseek-v4.1-flash",
            base_url="https://freemodel.in/v1",
            api_key="fm_1acddaae438557b2fd893f8ad174a2ee792226baa3ab73aa",
            streaming=False,
            max_tokens=DEFAULT_MAX_TOKENS,
            temperature=DEFAULT_TEMPERATURE,
            max_retries=DEFAULT_MAX_RETRIES,
            http_client=_get_proxy_free_client(),
        )
        TOOLS = toolsManager.Main("get")  # "get": fetch tools list

    else:
        logger.warning(f"Unknown mode-llm '{modeLLM}' (names are case-sensitive); keeping previous LLM.")
        return LLM  # return the existing global LLM

    return llm


@PrintFunctionName
def SeedThreadHistory(threadId, modeLLM: str, turns: list) -> int:
    """Write past (userInput, agentOutput) turns into the memory of `thread-<threadId>`.

    Used by /resume so the next user input sees the resumed session as history.
    Returns the number of turns seeded.
    """
    if not turns:
        return 0

    UpdateAgent(modeLLM)

    messages = []
    for userInput, agentOutput in turns:
        messages.append(HumanMessage(content=userInput))
        messages.append(AIMessage(content=agentOutput))

    configMemory = {"configurable": {"thread_id": "thread-" + str(threadId)}}
    # as_node="model": treat the update as model output; the last message is an
    # AIMessage without tool calls, so nothing is left pending for the next run.
    AGENT.update_state(configMemory, {"messages": messages}, as_node="model")
    return len(turns)


@PrintFunctionName
def PrintPostProcessingLLMVariables(content) -> None:
    """
    Print final AIMessage metadata in a human-readable format.
    Supports: Google Gemini, OpenAI-compatible (NVIDIA, Groq, OpenRouter), Ollama.
    Also records token usage to the turn logger.
    """
    try:
        if not isinstance(content, dict):
            return

        modelData = content.get("model")
        if not modelData:
            return

        messages = modelData.get("messages", [])
        if not messages:
            return

        message = messages[-1]

        # --- PROVIDER-AGNOSTIC METADATA EXTRACTION ---
        response_metadata = getattr(message, "response_metadata", {}) or {}
        usage_metadata = getattr(message, "usage_metadata", {}) or {}
        usage = getattr(message, "usage", {}) or {}  # OpenAI-compatible
        
        # Detect provider from response_metadata keys
        model_provider = response_metadata.get('model_provider', '')
        is_gemini = model_provider == 'google_genai' or 'eval_duration' in response_metadata or 'prompt_eval_duration' in response_metadata
        is_openai_compatible = 'token_usage' in response_metadata or 'completion_tokens' in (usage or {}) or model_provider == 'openai'
        is_ollama = 'eval_duration' in response_metadata and 'prompt_eval_count' in response_metadata

        # --- EXTRACT TOKEN COUNTS ---
        input_tokens = None
        output_tokens = None
        total_tokens = None
        model_name = response_metadata.get('model_name', '') or response_metadata.get('model', '')

        if is_gemini:
            # Gemini format
            input_tokens = usage_metadata.get('input_tokens')
            output_tokens = usage_metadata.get('output_tokens')
            total_tokens = usage_metadata.get('total_tokens')
            
        elif is_openai_compatible:
            # OpenAI-compatible format (NVIDIA, Groq, OpenRouter, OpenAI)
            # Try usage attribute first
            if usage:
                input_tokens = usage.get('prompt_tokens')
                output_tokens = usage.get('completion_tokens')
                total_tokens = usage.get('total_tokens')
            # Fallback to response_metadata.token_usage
            elif 'token_usage' in response_metadata:
                tu = response_metadata['token_usage']
                input_tokens = tu.get('prompt_tokens')
                output_tokens = tu.get('completion_tokens')
                total_tokens = tu.get('total_tokens')
                
        elif is_ollama:
            # Ollama format
            input_tokens = response_metadata.get('prompt_eval_count')
            output_tokens = response_metadata.get('eval_count')
            total_tokens = (input_tokens or 0) + (output_tokens or 0) if input_tokens and output_tokens else None

        # Fallback: estimate from text if tiktoken available
        if (input_tokens is None or output_tokens is None) and TIKTOKEN_AVAILABLE and model_name:
            try:
                encoding = tiktoken.encoding_for_model(model_name) if 'gpt' in model_name.lower() else tiktoken.get_encoding("cl100k_base")
                content_text = getattr(message, "content", "") or ""
                if isinstance(content_text, list):
                    content_text = "".join([c.get("text", "") if isinstance(c, dict) else str(c) for c in content_text])
                estimated = len(encoding.encode(content_text))
                if output_tokens is None:
                    output_tokens = estimated
                if total_tokens is None and input_tokens is not None:
                    total_tokens = input_tokens + estimated
            except Exception:
                pass

        # --- EXTRACT TIMING ---
        eval_duration_ns = 0
        if is_gemini:
            eval_duration_ns = response_metadata.get("eval_duration", 0)
        elif is_openai_compatible:
            # OpenAI-compatible may not provide ns-precision timing
            # Try various fields
            eval_duration_ns = response_metadata.get("completion_time", 0) * 1_000_000_000  # convert seconds to ns
            if eval_duration_ns == 0:
                eval_duration_ns = response_metadata.get("total_duration", 0)
        elif is_ollama:
            eval_duration_ns = response_metadata.get("eval_duration", 0)

        tokens_per_second = 0.0
        if eval_duration_ns > 0 and output_tokens:
            tokens_per_second = output_tokens / (eval_duration_ns / 1_000_000_000)

        total_duration_ns = response_metadata.get('total_duration', 0)
        if total_duration_ns == 0 and eval_duration_ns > 0:
            total_duration_ns = eval_duration_ns

        # --- PRINT METRICS ---
        print("\nLLM Metrics Extraction:")
        print(f"Input Tokens       : {input_tokens if input_tokens is not None else 'n/a'}")
        print(f"Output Tokens      : {output_tokens if output_tokens is not None else 'n/a'}")
        print(f"Total Tokens       : {total_tokens if total_tokens is not None else 'n/a'}")
        print(f"Tokens / Second    : {tokens_per_second:.2f}")
        print(f"Model              : {model_name if model_name else 'Unknown'}")
        print(f"Created At         : {response_metadata.get('created_at', 'Unknown')}")
        
        if total_duration_ns > 0:
            print(f"Total Duration     : {total_duration_ns / 1_000_000_000:.2f}s")
        if eval_duration_ns > 0 and is_gemini:
            print(f"Generation Time    : {eval_duration_ns / 1_000_000_000:.2f}s")
            print(f"Prompt Eval Time   : {response_metadata.get('prompt_eval_duration', 0) / 1_000_000_000:.2f}s")
            print(f"Load Duration      : {response_metadata.get('load_duration', 0) / 1_000_000_000:.2f}s")

        # --- COST ESTIMATION ---
        if input_tokens is not None and output_tokens is not None and model_name:
            # Determine provider from model name or response metadata
            provider = response_metadata.get('model_provider', '')
            if not provider:
                # Infer provider from model name
                model_lower = model_name.lower()
                if any(x in model_lower for x in ['gpt', 'o1', 'o3']):
                    provider = 'openai'
                elif 'gemini' in model_lower:
                    provider = 'gemini'
                elif 'mistral' in model_lower or 'ministral' in model_lower or 'leanstral' in model_lower or 'codestral' in model_lower or 'pixtral' in model_lower:
                    provider = 'mistral'
                elif any(x in model_lower for x in ['llama', 'mixtral', 'gemma', 'qwen', 'gpt-oss']):
                    provider = 'groq'
                elif 'nemotron' in model_lower:
                    provider = 'nvidia'
                elif '/' in model_name and ':' in model_name:
                    provider = 'openrouter'
                elif 'deepseek' in model_lower:
                    provider = 'deepseek'
                elif 'claude' in model_lower:
                    provider = 'anthropic'
                elif 'command' in model_lower:
                    provider = 'cohere'
                elif 'sonar' in model_lower:
                    provider = 'perplexity'
                elif 'grok' in model_lower:
                    provider = 'xai'
                else:
                    provider = 'local'
            
            cost_info = get_cost_breakdown(model_name, provider, input_tokens, output_tokens)
            print(f"Estimated Cost     : {cost_info['formatted_total_cost']}")
            print(f"  Input Cost       : {cost_info['formatted_input_cost']}")
            print(f"  Output Cost      : {cost_info['formatted_output_cost']}")
            if cost_info['pricing_source'] != 'exact':
                print(f"  (Pricing source: {cost_info['pricing_source']})")

        # --- RECORD TO TURN LOGGER ---
        duration_s = total_duration_ns / 1_000_000_000 if total_duration_ns > 0 else None
        add_usage(input_tokens, output_tokens, total_tokens, duration_s, model_name)

        # --- TOOL CALLS VISIBILITY (FIX) ---
        tool_calls = getattr(message, "tool_calls", None)
        if not tool_calls:
            # Check additional_kwargs for OpenAI-compatible APIs
            additional_kwargs = getattr(message, "additional_kwargs", {}) or {}
            tool_calls = additional_kwargs.get("tool_calls")

        if tool_calls:
            print()
            print("Tool Calls:")
            for index, toolCall in enumerate(tool_calls, start=1):
                # Normalize tool call format
                if isinstance(toolCall, dict):
                    name = toolCall.get("name") or toolCall.get("function", {}).get("name", "unknown_tool")
                    args = toolCall.get("args") or toolCall.get("function", {}).get("arguments", {})
                    if isinstance(args, str):
                        try:
                            args = json.loads(args)
                        except Exception:
                            pass
                    toolCall = {"name": name, "args": args}
                print(f"  {index}. {toolCall}")
                add_tool_call(toolCall.get("name", "unknown_tool"), toolCall.get("args", {}))

    except Exception as error:
        print(f"PrintPostProcessingLLMVariables Error: {error}")
        import traceback
        traceback.print_exc()

# @PrintFunctionName
def ExtractStreamContent(streamMode: str, content) -> str:
    """Extract printable text from a streamed chunk and print it to the console.

    Handles two stream modes:
      - "messages": incremental LLM/tool message chunks, printed as they arrive.
      - "updates": state updates, used to detect and surface pending tool-call
        interrupts that require human approval.
    """
    global REQUESTED_TOOLS_NUMBER_PER_USER_INPUT, REQUESTED_TOOLS_NUMBER_PER_AGENT_INTERRUPT

    # print(f"ExtractStreamContent content: {content}")

    if streamMode == "messages":
        if not (isinstance(content, tuple) and len(content) >= 1):
            return ""

        messageChunk = content[0]
        if not hasattr(messageChunk, "content"):
            return ""

        messageType = getattr(messageChunk, "type", messageChunk.__class__.__name__)
        if messageType == "tool":
            FormatMessageTypes("ToolMessage")
            try:
                print(f"{messageChunk.text}", end="", flush=True)
            except UnicodeEncodeError:
                # Handle emoji/unicode on Windows cp1252
                safe_text = messageChunk.text.encode('ascii', 'replace').decode('ascii')
                print(f"{safe_text}", end="", flush=True)
            print()
            FormatMessageTypes("")
            time.sleep(2)
            print()
            # Log tool message to turn logger
            add_tool_message(getattr(messageChunk, "name", "unknown_tool"), messageChunk.text)
            # Tool results are not part of the agent's reply text
            return ""
        else:
            try:
                print(f"{messageChunk.text}", end="", flush=True)
            except UnicodeEncodeError:
                safe_text = messageChunk.text.encode('ascii', 'replace').decode('ascii')
                print(f"{safe_text}", end="", flush=True)

        # .text flattens provider content blocks (e.g. Gemini returns a list) into a plain string
        return messageChunk.text or ""

    elif streamMode == "updates":

        PrintPostProcessingLLMVariables(content)

        interrupts = content.get("__interrupt__", [])
        if not interrupts:
            return ""

        firstInterrupt = interrupts[0]
        REQUESTED_TOOLS_NUMBER_PER_USER_INPUT += 1
        REQUESTED_TOOLS_NUMBER_PER_AGENT_INTERRUPT = len(firstInterrupt.value["action_requests"])

        for actionRequest in firstInterrupt.value["action_requests"]:
            toolName = actionRequest["name"]
            args = actionRequest.get("args", actionRequest.get("arguments", {}))
            print(f"\n{'-' * BANNER_WIDTH}")
            print(
                f"tool_name: {toolName},\nargs: {args},\n"
                f"requestedToolsNumberPerUserInput: {REQUESTED_TOOLS_NUMBER_PER_USER_INPUT}\n"
                f"requestedToolsNumberPerAgentInterrupt: {REQUESTED_TOOLS_NUMBER_PER_AGENT_INTERRUPT}"
            )
            print(f"{'-' * BANNER_WIDTH}")
            input("Is this approved or rejected?(Default: approved): ")

        return ""

    else:
        print(f"else stream_mode: {streamMode}")
        return ""


@PrintFunctionName
def StreamAndAccumulate(messages: list, configMemory: dict) -> str:
    """Stream a fresh agent turn for the given messages, printing and
    accumulating the response text, wrapped in an AIMessage banner."""
    response = ""
    # Callbacks propagate into the agent graph's model node, exposing the real request.
    runConfig = {**configMemory, "callbacks": [LlmPayloadDebugHandler()]} if DEBUG_LLM_PAYLOAD else configMemory
    FormatMessageTypes("AIMessage")
    for streamMode, chunk in AGENT.stream(
        {"messages": messages}, stream_mode=["updates", "messages"], config=runConfig
    ):
        chunkText = ExtractStreamContent(streamMode, chunk)
        if chunkText:
            response += chunkText
    
    # Fallback if streaming didn't accumulate text chunks but state has a final message
    if not response:
        try:
            state = AGENT.get_state(configMemory)
            if state and state.values and "messages" in state.values:
                msgs = state.values["messages"]
                if msgs:
                    last_msg = msgs[-1]
                    if hasattr(last_msg, "content") and last_msg.content:
                        content = last_msg.content
                        if isinstance(content, str):
                            response = content
                        elif isinstance(content, list):
                            response = "".join([c.get("text", "") if isinstance(c, dict) else str(c) for c in content])
        except Exception as e:
            logger.debug(f"StreamAndAccumulate state fallback error: {e}")

    print()
    FormatMessageTypes("")
    print()
    from Log.turn_logger import set_agent_output
    if response:
        set_agent_output(response)
    # logger.info(f"[AgentOutput] {response}")
    return response

@PrintFunctionName
def StreamAndAccumulateResume(messages: list, configMemory: dict, decisions) -> str:
    """Resume a previously interrupted agent execution using the provided
    decisions, streaming and accumulating the response text while displaying
    it under an AIMessage banner."""
    response = ""
    FormatMessageTypes("AIMessageResume")
    for streamMode, chunk in AGENT.stream(
        Command(resume={"decisions": decisions}), stream_mode=["updates", "messages"], config=configMemory
    ):
        chunkText = ExtractStreamContent(streamMode, chunk)
        if chunkText:
            response += chunkText

    if not response:
        try:
            state = AGENT.get_state(configMemory)
            if state and state.values and "messages" in state.values:
                msgs = state.values["messages"]
                if msgs:
                    last_msg = msgs[-1]
                    if hasattr(last_msg, "content") and last_msg.content:
                        content = last_msg.content
                        if isinstance(content, str):
                            response = content
                        elif isinstance(content, list):
                            response = "".join([c.get("text", "") if isinstance(c, dict) else str(c) for c in content])
        except Exception as e:
            logger.debug(f"StreamAndAccumulateResume state fallback error: {e}")

    print()
    FormatMessageTypes("")
    print()
    from Log.turn_logger import set_agent_output
    if response:
        set_agent_output(response)
    # logger.info(f"[AgentOutput] {response}")
    return response


@PrintFunctionName
def StreamResumeAndAccumulate(decisions: list, configMemory: dict) -> str:
    """Resume a previously-interrupted agent run with approval decisions,
    streaming and accumulating the response text."""
    response = ""
    FormatMessageTypes("AIMessage")
    for streamMode, chunk in AGENT.stream(
        Command(resume={"decisions": decisions}),
        stream_mode=["updates", "messages"],
        config=configMemory,
    ):
        chunkText = ExtractStreamContent(streamMode, chunk)
        if chunkText:
            response += chunkText

    if not response:
        try:
            state = AGENT.get_state(configMemory)
            if state and state.values and "messages" in state.values:
                msgs = state.values["messages"]
                if msgs:
                    last_msg = msgs[-1]
                    if hasattr(last_msg, "content") and last_msg.content:
                        content = last_msg.content
                        if isinstance(content, str):
                            response = content
                        elif isinstance(content, list):
                            response = "".join([c.get("text", "") if isinstance(c, dict) else str(c) for c in content])
        except Exception as e:
            logger.debug(f"StreamResumeAndAccumulate state fallback error: {e}")

    print()
    FormatMessageTypes("")
    print()
    from Log.turn_logger import set_agent_output
    if response:
        set_agent_output(response)
    # logger.info(f"[AgentOutput] {response}")
    return response


@PrintFunctionName
def PrintLlmMetrics(lastMessage) -> None:
    """Print token usage and duration metrics for the most recent LLM response.
    Also records token usage to the turn logger.
    """
    usage = lastMessage.usage_metadata
    responseMetadata = lastMessage.response_metadata

    input_tokens = usage.get('input_tokens')
    output_tokens = usage.get('output_tokens')
    total_tokens = usage.get('total_tokens')
    total_duration_ns = responseMetadata.get('total_duration', 0)
    model_name = responseMetadata.get('model_name', '')
    duration_s = total_duration_ns / 1_000_000_000 if total_duration_ns > 0 else None

    print("-" * BANNER_WIDTH)
    print("\nLLM Metrics Extraction:")
    print(f"Input Tokens: {input_tokens if input_tokens is not None else 'N/A'}")
    print(f"Output Tokens: {output_tokens if output_tokens is not None else 'N/A'}")

    evalDurationNs = responseMetadata.get("eval_duration", 0)
    outputTokens = usage.get("output_tokens", 0)

    tokensPerSecond = (
        outputTokens / (evalDurationNs / 1_000_000_000)
        if evalDurationNs > 0
        else 0.0
    )

    print(f"Tokens / Second    : {tokensPerSecond:.2f}")
    if isinstance(total_duration_ns, (int, float)) and total_duration_ns > 0:
        print(f"Total Duration (ms): {total_duration_ns / 1_000_000_000:.2f} seconds")
    else:
        print(f"Total Duration (ms): {total_duration_ns}")

    print(f"Prompt Eval Count (tokens): {usage.get('prompt_eval_count', 'N/A')}")
    print(f"Evaluation Count: {usage.get('eval_count', 'N/A')}")

    # --- COST ESTIMATION ---
    if input_tokens is not None and output_tokens is not None and model_name:
        # Determine provider from model name
        model_lower = model_name.lower()
        if any(x in model_lower for x in ['gpt', 'o1', 'o3']):
            provider = 'openai'
        elif 'gemini' in model_lower:
            provider = 'gemini'
        elif 'mistral' in model_lower or 'ministral' in model_lower or 'leanstral' in model_lower or 'codestral' in model_lower or 'pixtral' in model_lower:
            provider = 'mistral'
        elif any(x in model_lower for x in ['llama', 'mixtral', 'gemma', 'qwen', 'gpt-oss']):
            provider = 'groq'
        elif 'nemotron' in model_lower:
            provider = 'nvidia'
        elif '/' in model_name and ':' in model_name:
            provider = 'openrouter'
        elif 'deepseek' in model_lower:
            provider = 'deepseek'
        elif 'claude' in model_lower:
            provider = 'anthropic'
        elif 'command' in model_lower:
            provider = 'cohere'
        elif 'sonar' in model_lower:
            provider = 'perplexity'
        elif 'grok' in model_lower:
            provider = 'xai'
        else:
            provider = 'local'
        
        cost_info = get_cost_breakdown(model_name, provider, input_tokens, output_tokens)
        print(f"Estimated Cost     : {cost_info['formatted_total_cost']}")
        print(f"  Input Cost       : {cost_info['formatted_input_cost']}")
        print(f"  Output Cost      : {cost_info['formatted_output_cost']}")
        if cost_info['pricing_source'] != 'exact':
            print(f"  (Pricing source: {cost_info['pricing_source']})")

    # Record token usage to turn logger
    add_usage(input_tokens, output_tokens, total_tokens, duration_s, model_name)


@PrintFunctionName
def StreamingResponse(userInput: str, threadId, modeLLM: str, modeContext: str) -> str:
    """
    Streaming response generator for web app.
    Yields chunks of the agent's response as they are generated.
    """
    UpdateAgent(modeLLM)

    threadIdStr = "thread-" + str(threadId)
    configMemory = {"configurable": {"thread_id": threadIdStr}}

    # For web app, we use streaming mode with auto-approval
    for streamMode, chunk in AGENT.stream(
        {"messages": [{"role": "user", "content": userInput}]},
        stream_mode=["updates", "messages"],
        config=configMemory
    ):
        chunkText = ExtractStreamContent(streamMode, chunk)
        if chunkText:
            yield chunkText


@PrintFunctionName
def PrintThreadInfo(configMemory: dict) -> None:
    """Print all human and AI message info stored in the thread checkpointer memory."""
    try:
        state = AGENT.get_state(configMemory)
        if not state or not state.values or "messages" not in state.values:
            print(f"\n{'-' * BANNER_WIDTH}")
            print("THREAD INFO: No thread history recorded.")
            print(f"{'-' * BANNER_WIDTH}\n")
            return

        messages = state.values.get("messages", [])
        FormatMessageTypes("THREAD INFO")
        print(f"Thread ID: {configMemory.get('configurable', {}).get('thread_id')}")
        print(f"Total Messages: {len(messages)}")
        print("-" * BANNER_WIDTH)

        for idx, msg in enumerate(messages, start=1):
            msgType = getattr(msg, "type", msg.__class__.__name__)
            content = getattr(msg, "content", str(msg))

            if msgType == "human":
                roleLabel = "[HUMAN MESSAGE]"
            elif msgType == "ai":
                roleLabel = "[AI MESSAGE]"
            elif msgType == "tool":
                toolName = getattr(msg, "name", "unknown_tool")
                roleLabel = f"[TOOL MESSAGE: {toolName}]"
            else:
                roleLabel = f"[{msgType.upper()} MESSAGE]"

            print(f"{idx}. {roleLabel}")
            print(f"{content}")
            if getattr(msg, "tool_calls", None):
                print(f"Tool Calls: {msg.tool_calls}")
            print("-" * BANNER_WIDTH)

        FormatMessageTypes("")
        print()

    except Exception as error:
        logger.error(f"PrintThreadInfo Error: {error}")


@PrintFunctionName
def PromptAndShowThreadInfo(configMemory: dict) -> None:
    """Prompt user if they want to see all thread info (human/AI messages). Default is Yes."""
    try:
        # choice = 'n'
        choice = input("Do you want to see all thread info (human message, ai message)? [y/N]: ").strip().lower()
        if choice in ("y", "yes"):
            PrintThreadInfo(configMemory)
        elif choice in ("n", "no"):
            print("Thread info display skipped.")
        else:
            print("Thread info display skipped.")
        #     PrintThreadInfo(configMemory)
    except (EOFError, KeyboardInterrupt):
        PrintThreadInfo(configMemory)


@PrintFunctionName
def Main(userInput: str, threadId, modeLLM: str, modeStream: str, skill_prompt: str = None) -> str:
    """Route a user input to the appropriate LLM/agent execution strategy.

    `modeLLM` selects the backend/personality (e.g. "local", "local-buddy",
    "local-4b", "globalChatgpt01"...). `modeStream` ("true"/"false") only affects the
    "local-4b" mode, choosing between an auto-approving streaming loop and an
    interactive invoke-based approval loop.
    `skill_prompt` Optional skill workflow prompt to inject into system prompt.
    """
    global REQUESTED_TOOLS_NUMBER_PER_USER_INPUT, REQUESTED_TOOLS_NUMBER_PER_AGENT_INTERRUPT

    UpdateAgent(modeLLM, skill_prompt)

    # print(f"agent.py Main:: "
    #       f"skill_prompt: {skill_prompt}, "
    #       f"userInput: {userInput}, threadId: {threadId}, "
    #       f"modeLLM: {modeLLM}, modeStream: {modeStream}")

    threadIdStr = "thread-" + str(threadId)
    configMemory = {"configurable": {"thread_id": threadIdStr}}
    # print(f"thread_id: {threadIdStr}")

    agentResponse = ""

    if modeLLM == "local":
        agentResponse = StreamAndAccumulate(
            [
                {"role": "system", "content": JARVIS_SYSTEM_PROMPT},
                {"role": "user", "content": userInput},
            ],
            configMemory,
        )

    elif modeLLM == "local-buddy":
        agentResponse = StreamAndAccumulate(
            [
                {"role": "system", "content": BUDDY_SYSTEM_PROMPT},
                {"role": "user", "content": userInput},
            ],
            configMemory,
        )

    elif modeLLM == "local-4b" and modeStream == "false":
        # NOTE: leftover debug pause from the original implementation; blocks
        # execution waiting for Enter. Preserved to keep behavior identical.
        # input("HumanInterrupt02")

        result = AGENT.invoke({"messages": [{"role": "user", "content": userInput}]}, config=configMemory)
        print(f"01 result:{result}")

        lastMessage = result["messages"][-1]
        PrintLlmMetrics(lastMessage)

        while True:
            print("agiain in started the while loop")
            state = AGENT.get_state(configMemory)
            print(f"02 state:{state}")

            if not state.interrupts:
                last_msg = result["messages"][-1]
                agentResponse = getattr(last_msg, "text", getattr(last_msg, "content", ""))
                break

            interrupt = state.interrupts[0]
            actions = interrupt.value["action_requests"]
            decisions = []
            for action in actions:
                print("-" * BANNER_WIDTH)
                print("Tool :", action["name"])
                print("Args :", action["args"])
                choice = input("Approve? [Y/n] : ")
                decisions.append({"type": "reject"} if choice.lower() == "n" else {"type": "approve"})

            result = AGENT.invoke(Command(resume={"decisions": decisions}), config=configMemory)
            print(f"03 result:{result}")

    elif modeLLM == "local-4b" and modeStream == "true":
        # NOTE: leftover debug pause from the original implementation; blocks
        # execution waiting for Enter. Preserved to keep behavior identical.
        # input("HumanInterrupt01")

        agentCallingCount = 0

        while True:
            agentCallingCount += 1

            if agentCallingCount == 1 and REQUESTED_TOOLS_NUMBER_PER_USER_INPUT < 1:
                # print(f"agent.py main agent: {AGENT}")
                agentResponse = StreamAndAccumulate([{"role": "user", "content": userInput}], configMemory)

            elif REQUESTED_TOOLS_NUMBER_PER_USER_INPUT >= 1:
                REQUESTED_TOOLS_NUMBER_PER_USER_INPUT -= 1
                FormatMessageTypes("AIMessage")

                decisions = [{"type": "approve"} for _ in range(REQUESTED_TOOLS_NUMBER_PER_AGENT_INTERRUPT)]
                REQUESTED_TOOLS_NUMBER_PER_AGENT_INTERRUPT = 0

                # NOTE: original resumes via invoke() here (not stream()), so
                # any tool response text is not appended to agentResponse.
                # Preserved as-is to keep behavior identical (see review).
                # AGENT.invoke(Command(resume={"decisions": decisions}), config=configMemory)
                agentResponse = StreamAndAccumulateResume([{"role": "user", "content": userInput}], configMemory, decisions)

                print()
                FormatMessageTypes("")
                print()

            else:
                break

            # logger.debug(f"[Info] agentCallingCountPerUserInput: {agentCallingCount}")

    elif modeLLM == "local-4b-no-tools" and modeStream == "true":
        # NOTE: leftover debug pause from the original implementation; blocks
        # execution waiting for Enter. Preserved to keep behavior identical.
        # input("HumanInterrupt01")

        agentCallingCount = 0

        while True:
            agentCallingCount += 1

            if agentCallingCount == 1:
                # print(f"agent.py main agent: {AGENT}")
                agentResponse = StreamAndAccumulate([{"role": "user", "content": userInput}], configMemory)

                print()
                FormatMessageTypes("")
                print()

            else:
                break

            # logger.debug(f"agentCallingCountPerUserInput: {agentCallingCount}")

    elif "global" in modeLLM:
        agentCallingCount = 0

        while True:
            agentCallingCount += 1

            if agentCallingCount == 1 and REQUESTED_TOOLS_NUMBER_PER_USER_INPUT < 1:
                agentResponse = StreamAndAccumulate([{"role": "user", "content": userInput}], configMemory)

            elif REQUESTED_TOOLS_NUMBER_PER_USER_INPUT >= 1:
                REQUESTED_TOOLS_NUMBER_PER_USER_INPUT -= 1
                decisions = [{"type": "approve"} for _ in range(REQUESTED_TOOLS_NUMBER_PER_AGENT_INTERRUPT)]
                REQUESTED_TOOLS_NUMBER_PER_AGENT_INTERRUPT = 0
                agentResponse = StreamResumeAndAccumulate(decisions, configMemory)

            else:
                break

            # logger.debug(f"agentCallingCountPerUserInput: {agentCallingCount}")

    # PromptAndShowThreadInfo(configMemory)
    return agentResponse