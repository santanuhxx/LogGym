---
title: LogGym
emoji: 🖥️
colorFrom: blue
colorTo: green
sdk: docker
pinned: false
---

<div align="center">

```
██╗      ██████╗  ██████╗      ██████╗ ██╗   ██╗███╗   ███╗
██║     ██╔═══██╗██╔════╝     ██╔════╝ ╚██╗ ██╔╝████╗ ████║
██║     ██║   ██║██║  ███╗    ██║  ███╗ ╚████╔╝ ██╔████╔██║
██║     ██║   ██║██║   ██║    ██║   ██║  ╚██╔╝  ██║╚██╔╝██║
███████╗╚██████╔╝╚██████╔╝    ╚██████╔╝   ██║   ██║ ╚═╝ ██║
╚══════╝ ╚═════╝  ╚═════╝      ╚═════╝    ╚═╝   ╚═╝     ╚═╝
```

# 🖥️ LogGym: Production Log Analysis Environment

**A high-fidelity Reinforcement Learning environment for automated server log analysis and incident remediation.**

[![Python](https://img.shields.io/badge/Python-3.10+-3776AB?style=for-the-badge&logo=python&logoColor=white)](https://python.org)
[![FastAPI](https://img.shields.io/badge/FastAPI-0.100+-009688?style=for-the-badge&logo=fastapi&logoColor=white)](https://fastapi.tiangolo.com)
[![OpenEnv](https://img.shields.io/badge/Meta-OpenEnv-0467DF?style=for-the-badge&logo=meta&logoColor=white)](https://github.com/meta-llama/openenv)
[![Hugging Face](https://img.shields.io/badge/🤗%20HuggingFace-Space-FFD21E?style=for-the-badge)](https://huggingface.co/spaces/santanu-haldar/loggym)
[![License](https://img.shields.io/badge/License-MIT-green?style=for-the-badge)](LICENSE)

<br/>

> *"Give an LLM agent a log file, and it answers one incident. Train it in LogGym, and it handles production forever."*

<br/>

**📊 Baseline Score: `0.954 / 1.000` — Llama-3.1-8B on 3 episodes**

</div>

---

## 🌍 What is LogGym?

LogGym simulates a **real-world DevOps on-call scenario** where an AI agent acts as a Junior Site Reliability Engineer (SRE). Every episode, the agent receives a batch of raw production server logs and must:

1. **Count** exactly how many critical `[ERROR]` lines exist
2. **Identify** which specific microservice is the root cause of the failure  
3. **Prescribe** a concrete technical remediation to restore the service

Built on **Meta's OpenEnv framework**, LogGym provides a standardized, reproducible interface for training and evaluating LLM-based agents on real infrastructure tasks — bridging the gap between NLP benchmarks and real-world DevOps automation.

```
┌─────────────────────────────────────────────────────────────┐
│  Raw Production Logs  →  AI Agent  →  Incident Resolution   │
│                                                             │
│  [ERROR] 2024-01-15T10:23:41 database Connection refused   │
│  [INFO]  2024-01-15T10:23:42 api     Request received      │  →  Agent  →  Fix!
│  [ERROR] 2024-01-15T10:23:43 database Timeout after 30s    │
│  [WARN]  2024-01-15T10:23:44 cache   Memory pressure high  │
└─────────────────────────────────────────────────────────────┘
```

---

## 🎯 Task Curriculum & Reward Structure

LogGym uses a **3-stage progressive curriculum** that mirrors real SRE incident response:

| Stage | Task | Difficulty | Max Reward | Skills Tested |
|-------|------|------------|------------|---------------|
| **Task 1** | Exact count of `[ERROR]` lines | 🟢 Easy | `0.35` | Log parsing, precision counting |
| **Task 2** | Identify the guilty service (Root Cause) | 🟡 Medium | `0.30` | Pattern recognition, service attribution |
| **Task 3** | Suggest technical fix with key components | 🔴 Hard | `0.35` | Domain knowledge, remediation reasoning |

**Total Possible Reward: `1.00`**

### Reward Philosophy
- **Task 1** is deterministic — wrong count = no partial credit
- **Task 2** accepts minor variations (e.g. `"database"` vs `"db-service"`)
- **Task 3** uses keyword matching against a curated fix taxonomy (connection pool, memory, token refresh, etc.)

---

## 📈 Baseline Evaluation Results

Evaluated using **Llama-3.1-8B-Instant** (via Groq) across 3 production log scenarios with the upgraded deterministic + LLM hybrid agent:

```
╔══════════════════════════════════════════╗
║         EVALUATION SUMMARY               ║
╠══════════════════════════════════════════╣
║  Episodes Run    :  3                    ║
║  Average Score   :  0.954 / 1.000  ✅   ║
║  Min Score       :  0.950               ║
║  Max Score       :  0.956               ║
╚══════════════════════════════════════════╝
```

> 📸 See `evaluation_screenshot.png` in the root directory for full terminal output.

---

## 🚀 Getting Started

### Prerequisites

- Python 3.10+
- A [Groq API key](https://console.groq.com) (free tier works fine) or any OpenAI-compatible API

### 1. Clone & Install

```bash
git clone https://github.com/batman-512/LogGym.git
cd LogGym
pip install -e .
```

### 2. Start the Environment Server

```bash
# Start the FastAPI environment server on port 8000
python -m uvicorn server.app:app --host 0.0.0.0 --port 8000
```

You should see:
```
INFO:     Uvicorn running on http://0.0.0.0:8000 (Press CTRL+C to quit)
INFO:     LogGym environment ready ✅
```

### 3. Set API Credentials

```bash
export OPENAI_API_KEY="your_groq_or_openai_key_here"

# Optional: override model or base URL
export OPENAI_BASE_URL="https://api.groq.com/openai/v1"   # default
export OPENAI_MODEL="llama-3.1-8b-instant"                # default
```

### 4. Run the Baseline Agent

```bash
python baseline.py
```

Expected output:
```
============================================================
Episode 1
============================================================
[LOG PREVIEW] [ERROR] 2024-01-15T10:23:41 database ...

--- Step 1 ---
Task Level : 1
Question   : How many [ERROR] lines are in the log?
[Deterministic] Error count: 7
Agent Answer: 7
Feedback   : Correct! ✅
Reward     : 0.350

--- Step 2 ---
Task Level : 2
...
✅ Episode Finished!
```

---

## 🐳 Docker Deployment

```bash
# Build the image
docker build -t loggym-server ./server

# Run the container
docker run -p 8000:8000 loggym-server
```

Or use the hosted version on Hugging Face Spaces:
```python
ENV_URL = "https://santanu-haldar-loggym.hf.space"
```

---

## 📁 Project Structure

```
LogGym/
│
├── server/
│   ├── app.py                           # FastAPI server & REST endpoints
│   ├── log_analysis_env_environment.py  # Core env logic, graders & reward fn
│   └── Dockerfile                       # Container definition
│
├── models.py                            # Pydantic Action/Observation schemas
├── client.py                            # LogAnalysisEnv async client wrapper
├── baseline.py                          # Upgraded hybrid agent (deterministic + LLM)
├── openenv.yaml                         # OpenEnv environment manifest
└── README.md                            # You are here
```

---

## 🧠 Agent Architecture

The baseline agent uses a **hybrid deterministic + LLM strategy** for maximum accuracy:

```
                    ┌──────────────────────┐
                    │   Raw Log Text        │
                    └──────────┬───────────┘
                               │
              ┌────────────────▼─────────────────┐
              │         Task Router               │
              └──┬──────────────┬────────────────┘
                 │              │              │
           Task 1          Task 2          Task 3
              │              │              │
    ┌─────────▼──┐   ┌───────▼──────┐  ┌───▼──────────────┐
    │  Regex     │   │  Regex first │  │  LLM (CoT prompt) │
    │  Counter   │   │  + LLM       │  │  chain-of-thought  │
    │  (no LLM)  │   │  fallback    │  │  FIX: format       │
    └────────────┘   └──────────────┘  └───────────────────┘
                               │
                    ┌──────────▼───────────┐
                    │  Feedback-Aware Retry │
                    │  (if incorrect ↩️)    │
                    └──────────────────────┘
```

**Key Design Decisions:**
- **Task 1** is fully deterministic — zero LLM calls, zero hallucination risk
- **Task 2** uses regex extraction (saves tokens, avoids LLM errors on pattern matching)
- **Task 3** uses structured CoT: _What failed? → Why? → Fix?_
- **Retry loop** feeds environment feedback back into the LLM prompt for self-correction

---

## 🔌 API Reference

### Environment Endpoints

| Method | Endpoint | Description |
|--------|----------|-------------|
| `POST` | `/reset` | Start a new episode, receive initial observation |
| `POST` | `/step` | Submit an answer, receive reward + next observation |
| `GET` | `/health` | Server health check |

### Observation Schema

```python
class LogAnalysisObservation(BaseModel):
    log_text: str          # Raw server log content
    task_level: int        # Current task (1, 2, or 3)
    task_question: str     # Natural language question to answer
    feedback: str          # Feedback from previous action
    all_tasks_done: bool   # True when all 3 tasks are complete
```

### Action Schema

```python
class LogAnalysisAction(BaseModel):
    answer: str            # Agent's answer to the current task
```

---

## 🤝 Built With

| Technology | Role |
|-----------|------|
| [Meta OpenEnv](https://github.com/meta-llama/openenv) | Standardized RL environment framework |
| [FastAPI](https://fastapi.tiangolo.com) | High-performance async environment server |
| [Llama-3.1-8B](https://huggingface.co/meta-llama/Llama-3.1-8B) | Baseline agent intelligence |
| [Groq](https://groq.com) | Ultra-fast LLM inference |
| [Pydantic](https://docs.pydantic.dev) | Schema validation for actions/observations |
| [Hugging Face Spaces](https://huggingface.co/spaces) | Cloud deployment |

---

## 🏆 Hackathon

> **Built for the [OpenEnv AI Hackathon](https://huggingface.co/openenv-hackathon) by Meta × Hugging Face × PyTorch**

LogGym demonstrates how RL environments can be used to evaluate and improve LLM agents on **grounded, real-world infrastructure tasks** — not just academic benchmarks.

---

## 📄 License

MIT License — see [LICENSE](LICENSE) for details.

---

<div align="center">

**Made with ☕ and `[ERROR]` logs by [batman-512](https://github.com/batman-512)**

*If this helped you, please consider giving it a ⭐*

</div>
