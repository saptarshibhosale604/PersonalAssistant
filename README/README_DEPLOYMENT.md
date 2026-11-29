# Deployment Runbook

> **Mission:** Operational commands for Docker, CLI, Web App, SSH, and platform-specific execution. Battle-tested sequences only.

---

## CLI // WORKING

### Standard CLI Launch (Linux / Raspberry Pi)
```bash
# Build image
docker build -t personal_assistant .

# Run container with Ollama volume & project mount
sudo docker rm ollamaLocal -f && \
sudo docker run -d --rm \
  -v ollama:/root/.ollama \
  -v /home/ssbrpi/ProjectRpi:/root/ProjectRpi/ \
  -p 11434:11434 \
  --name ollamaLocal personal_assistant && \
sudo docker exec -it ollamaLocal sh -c '. /root/.profile; exec sh -l'
```

### Inside Container (after exec)
```bash
# Apply aliases from .profile
. /root/.profile

# Launch CLI
refresh && python /App/UI/cli.py

# Alternative direct launch
python /App/UI/cli.py
```

### Quick Commands
```bash
# View logs
cat /root/ProjectRpi/Rpi/PersonalAssistant/Log/log.log

# Upgrade langchain inside container
pip install --upgrade langchain
```

---

## WEB APP // WORKING

```bash
# Build
docker build -t personal_assistant .

# Run with web port exposed
docker rm ollamaLocal -f
docker run -d --rm \
  -v ollama:/root/.ollama \
  -v /home/ssbrpi/Project:/root/Project/ \
  -p 11434:11434 -p 5001:5001 \
  --name ollamaLocal personal_assistant

# Launch web app
docker exec -it ollamaLocal python /App/UI/WebApp/app.py
```

---

## TESTING

```bash
# Local test
refreshDir && cd . && python test04.py

# Docker test with Fabric
docker build -t personal_assistant .
docker rm ollamaLocal -f
docker run -d --rm -v ollama:/root/.ollama -v /home/ssbrpi/Project:/root/Project/ -p 11434:11434 --name ollamaLocal personal_assistant
docker exec -it ollamaLocal python /App/Fabric/script.py ai
docker exec -it ollamaLocal python /App/Fabric/script.py "hii there"
docker exec -it ollamaLocal python /App/Fabric/script.py pattern hii
```

---

## SSH OPERATIONS

### Host SSH Setup
```bash
eval "$(ssh-agent -s)"
ssh-add ~/.ssh/GitAuthentication/PersonalAssistant_01/id_rsa
```

### Inside Docker → Host Commands
```bash
# Install sshpass for password auth
apt update && apt install -y sshpass

# Working: sshpass with password
sshpass -p 'admin' ssh -o StrictHostKeyChecking=no ssbrpi@172.17.0.1 pwd

# Working: key-based (if keys configured)
ssh -o BatchMode=yes -o StrictHostKeyChecking=no ssbrpi@172.17.0.1 pwd
ssh ssbrpi@172.17.0.1 "java -version; pwd; echo 'hiii'"
```

### Install SSH Client (Alpine/Debian)
```bash
# Alpine
apk add openssh

# Debian/Ubuntu
apt update && apt install -y openssh-client
```

---

## DOCKER MAINTENANCE

```bash
# Rebuild & restart (full cycle)
docker build -t personal_assistant . && \
docker rm ollamaLocal -f && \
docker run -d --rm -v ollama:/root/.ollama -v /home/ssbrpi/Project:/root/Project/ -p 11434:11434 --name ollamaLocal personal_assistant && \
docker exec -it ollamaLocal /bin/sh

# Interactive shell with profile
sudo docker exec -it ollamaLocal sh -c '. /root/.profile; exec sh -l'
sudo docker exec -it ollamaLocal sh -c '. /root/ProjectRpi/Rpi/PersonalAssistant/Bashrc/.profile; exec sh -l'
```

---

## RASPBERRY PI SYSTEM MONITORING

```bash
# Power / clock / temp / voltage
vcgencmd pmic_read_adc EXT5V_V
vcgencmd measure_clock arm
vcgencmd measure_temp
vcgencmd measure_volts core

# Continuous watch
watch -n 1 'vcgencmd measure_temp && vcgencmd measure_clock arm'
```

---

## NVIM SESSION MANAGEMENT

```bash
# Open saved session
nvim -S my-session.vim

# Create / overwrite session
:mksession! my-session.vim

# Save all & quit
:qa

# Put current line into command line
:<C-r><C-l>
```

---

*Extracted from main README — Maintained by RPI Tactical AI*