# Development Setup & Environment Notes

> **Mission:** Platform-specific setup, virtual environments, API key management, and local model configuration. For developers working on the codebase.

---

## Windows Development

### ❌ Not Working
```powershell
python .\ui\cli.py
python .\toolsAskGPT.py (Get-Clipboard)
python .\toolsAskGPT.py (Get-Content -Raw)
```

### ✅ Working
```powershell
python -m UI.cli
```

---

## Virtual Environment (Linux / Raspberry Pi)

```bash
# Create venv
python3 -m venv venv

# Activate
source venv/bin/activate

# Run CLI
python -m UI.cli
```

---

## API Key Configuration

### Required Environment Variables
```bash
# OpenAI (if used)
export OPENAI_API_KEY="sk-proj-your-actual-api-key-here"
# export OPENAI_API_KEY=""  # to unset

# Google Gemini
export GOOGLE_API_KEY="your-google-key"

# Mistral AI
export MISTRAL_API_KEY="your-mistral-key"

# Groq (for globalGroq01, globalGroq02)
export GROQ_API_KEY="your-groq-key"

# OpenRouter (for globalOpenRouter01, globalOpenRouter02)
export OPENROUTER_API_KEY="your-openrouter-key"
```

### Persist in ~/.bashrc or ~/.profile
```bash
echo 'export GOOGLE_API_KEY="your-key"' >> ~/.bashrc
echo 'export GROQ_API_KEY="your-key"' >> ~/.bashrc
echo 'export OPENROUTER_API_KEY="your-key"' >> ~/.bashrc
source ~/.bashrc
```

---

## Python Dependencies

```bash
# Core LangChain packages
pip install langchain langchain_community langchain_ollama langchain_openai langchain_google_genai langchain_huggingface langchain_mistralai

# Additional utilities
pip3 install beautifulsoup4
pip install -U duckduckgo-search
```

---

## Dockerfile Additions (Append to Dockerfile)

```dockerfile
# Install Rust (stable)
RUN curl https://sh.rustup.rs -sSf | sh -s -- -y
ENV PATH="/root/.cargo/bin:${PATH}"

# Playwright dependencies
RUN playwright install-deps

# SSH client
RUN apt update && apt install -y openssh-client
```

---

## LM Studio Local Models

| Model | Size | Notes |
|---|---|---|
| google / gemma-4-e4b (Gemma4 7.9B) | 6.3 GB | Supports image input, reasoning, tool calling |
| Qwen3.5 9B Q4 | 6.5 GB | |
| Qwen3.5-4B-GGUF | 3.3 GB | https://huggingface.co/lmstudio-community/Qwen3.5-4B-GGUF |

**Links:**
- https://lmstudio.ai/models/google/gemma-4-e4b
- https://huggingface.co/lmstudio-community/Qwen3.5-4B-GGUF

---

## Git Authentication (SSH)

```bash
# Create a script for git push with auth
cat > git_push.sh << 'EOF'
#!/bin/bash
eval "$(ssh-agent -s)"
ssh-add ~/.ssh/GitAuthentication/PersonalAssistant_01/id_rsa
git push
EOF
chmod +x git_push.sh
```

---

## Temporary / Scratchpad Notes

```bash
# PySpark working directory
/home/ssbrpi/ProjectRpi/Rpi/PersonalAssistant/PySpark

# Sample CSV generation prompts (for testing)
# "create a sample csv file of customers"
# "create a sample csv file of customers table with 3 fields and 3 rows"
# "create a csv file for mobile phones with 10 rows and 4 columns"

# SSH test commands (reference)
sshpass -p 'admin' ssh -o StrictHostKeyChecking=no ssbrpi@172.17.0.1 pwd
sshpass -p 'admin' ssh -o StrictHostKeyChecking=no ssbrpi@172.17.0.1 /home/ssbrpi/Project/Fabric/fabric --version
```

---

*Extracted from main README — Maintained by RPI Tactical AI*