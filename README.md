# CommitHarmonic 🎶

CommitHarmonic is a modular, production-ready **Semantic Conventional Commit Agent** written in Python. It analyzes your local Git workspace changes, automatically generates standard semantic commit messages using Google Gemini with structured Pydantic schemas, and executes the commit after interactive terminal review.

Built with an **architecture-first mindset**, CommitHarmonic includes a custom offline failover parser that ensures the application remains 100% operational even if API limits are exhausted or internet connections fail.

---

## 🏗️ System Architecture

CommitHarmonic splits responsibilities across specialized, lightweight modules, ensuring strict isolation of concerns and infinite testability.

```mermaid
graph TD
    User([Terminal Execute]) --> Main[main.py: Orchestrator & CLI UX]
    Main --> Config[config.py: Env Loader & Validator]
    Main --> GitUtils[git_utils.py: CLI Wrapper]
    Main --> AIAgent[ai_agent.py: Gemini Engine]
    
    AIAgent -->|Try API| GeminiAPI[Google Gemini 2.5/2.0 Flash]
    GeminiAPI -->|429 Rate Limit / Error| RetryShield[Exponential Backoff Retries]
    RetryShield -->|API Exhausted| FallbackEngine[Local Rule-Based Parser]
    
    FallbackEngine -->|Deterministic JSON| Main
    GeminiAPI -->|Structured JSON via Pydantic| Main
```

---

## ✨ Key Features

- **Strict Schema Enforcement:** Utilizes **Pydantic** to force the AI to return data in a precise, guaranteed JSON structure. This eliminates random string variations and makes the system crash-proof.
- **Fail-Soft Model Failovers:** If the premium `gemini-2.5-flash` model is rate-limited, the agent automatically fails over to `gemini-2.0-flash`.
- **Offline Rule Engine:** If all API keys are exhausted, the agent automatically activates its local fallback compiler. It parses your diff, extracts changed files, detects scopes/extensions, and builds a perfect conventional commit completely offline!
- **Premium Console UX:** Beautiful ASCII titles, custom border panels, and keyboard-driven menus powered by `rich` and `questionary`.
- **Automatic Staging:** Detects both unstaged files and brand-new untracked files, prompting you to stage them interactively before generating the commit.

---

## 🛠️ Installation & Setup

### 1. Clone & Enter Directory
```bash
cd /Users/akashdhotre/Projects/commit-harmonic
```

### 2. Set Up Virtual Environment & Dependencies
Create an isolated environment and install the required packages:
```bash
python3 -m venv .venv
./.venv/bin/pip install -r requirements.txt
```

### 3. Configure Credentials
Create a `.env` file in the root directory:
```env
GEMINI_API_KEY=your_actual_google_api_key_here
```
*(You can get a free developer key instantly from [Google AI Studio](https://aistudio.google.com/)).*

---

## 🚀 How to Run

Simply execute the orchestrator from your project root:
```bash
./.venv/bin/python3 main.py
```

---

## 📄 Codebase Organization

- **`main.py`**: The conductor. Orchestrates progress states, checks staging requirements, renders user interfaces, and performs final executions.
- **`ai_agent.py`**: The brain. Manages the Gemini API configuration, enforces the `CommitMessageSchema` Pydantic model, and contains both our API retry shield and our deterministic local rule compiler.
- **`git_utils.py`**: The muscle. Formulates git shell commands safely using Python subprocesses and catches system exceptions.
- **`config.py`**: The gatekeeper. Handles `.env` loading and provides color-coded, step-by-step setup guides if credentials are missing.
