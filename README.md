# Resume Builder Microservice (`resume-builder`)

High-performance internal AI service for the **Reverse Recruiting as a Service** platform (`be-jobseeker`).

Generates **ATS-optimized, human-sounding, metric-dense tailored resumes** for experienced technical candidates (averaging **5 to 7 years of professional experience**) by semantically projecting candidate capabilities against target Job Descriptions (JDs).

Built with **Python 3.11+**, **FastAPI**, **Pydantic v2**, **Multi-Provider LLM Factory Architecture**, and **Fluid Delegated Typst Synthesis** with native vector compilation.

---

## 🏛️ System Architecture & Workflow Pipeline

Rather than forcing experienced profiles into rigid, static template slots (which fail for senior promotions, patents, or varying company cultures), the service delegates document generation across specialized LLM agents and a native typesetting compiler:

```
  Job Description (JD) + Fluid Candidate Profile
                         │
                         ▼
┌─────────────────────────────────────────────────────────────┐
│ 1. Career Strategist & Content Writer (Frontier LLM)        │  <-- DeepSeek-R1 / Claude 3.7 Sonnet / GPT-4o
│ • Semantically dissects Job Description & implicit needs    │
│ • Google X-Y-Z metric formula (Accomplished X by doing Y)   │
│ • Projects candidate authority; issues "Styling Intent"     │
└──────────────────────────────┬──────────────────────────────┘
                               │ Structured Content + Styling Intent
                               ▼
┌─────────────────────────────────────────────────────────────┐
│ 2. Document Architect & Typographic Designer (LLM)          │  <-- Claude 3.5 Sonnet / DeepSeek-V3 / GPT-4o
│ • Synthesizes complete, fluid Typst markup (.typ)           │
│ • Dynamically formats promotions, systems, open-source grids│
│ • Enforces strict line budgeting & vertical rhythm          │
└──────────────────────────────┬──────────────────────────────┘
                               │ Fluid Typst Source Code (.typ)
                               ▼
┌─────────────────────────────────────────────────────────────┐
│ 3. Deterministic Typst Compiler (Native Engine)             │  <-- Sub-25ms Native Binary Compiler
│ • Compiles .typ source code to vector PDF in < 25ms         │
│ • 100% selectable UTF-8 vector text (Flawless ATS parsing)  │
│ • Emits syntax diagnostics & exact rendered page count      │
└──────────────────────────────┬──────────────────────────────┘
                               │
               ┌───────────────┴───────────────┐
         [Compile Error /                [Compile OK]
          Page Overflow]                       │
               │                               ▼
               │                ┌─────────────────────────────┐
               │                │ 4. Automated Quality Critic │  <-- 5-Pillar Rubric (100 Pts)
               │                │    & ATS Inspector          │
               │                └──────────────┬──────────────┘
               │                               │
               │                 ┌─────────────┴─────────────┐
               │              [Fails Rubric]           [Passes ≥ 85%]
               │                 │                           │
               ▼                 ▼                           ▼
        ┌──────────────────────────────┐              ┌──────────────┐
        │ Self-Healing Feedback Loop   │              │ Return Final │
        │ Feeds compiler diagnostics + │              │ Vector PDF   │
        │ Critic audit back to Model 2 │              │ + Typst Code │
        │ (Automated retry max 2x)     │              └──────────────┘
        └──────────────────────────────┘
```

---

## 💎 Key Engineering Principles & Decisions

### 1. Fluid Typst Synthesis Over Rigid Templates
Static templates (e.g. Jinja/HTML or fixed LaTeX) artificially constrain experienced candidates with diverse career milestones (internal promotions, patents, open-source projects) and frequently suffer from awkward "1.2 page" layout spillage.  
Instead, **Model 2 directly writes clean Typst markup** tailored dynamically to the candidate's career narrative and target role density.

### 2. Multi-Stage Agent Specialization
* **Model 1 (Career Strategist):** Frontier reasoning model focusing on deep semantic alignment, executive pitching, and metric-dense bullet points.
* **Model 2 (Document Architect):** High-precision code/markup model generating compliant, elegant Typst layouts.
* **Model 3 (Quality Critic):** Objective auditor scoring the resume against our 5-pillar rubric.

### 3. Sub-25ms Vector PDF Compilation with Native Typst
Typst generates pristine vector-grade PDFs in **~15–30 milliseconds** with 100% selectable UTF-8 text streams parseable by all major ATS parsers (Workday, Greenhouse, Lever, Taleo), completely eliminating the rendering latency and memory overhead of headless Chromium / Puppeteer.

### 4. Automated Self-Healing Error Recovery
If the Typst compiler outputs a syntax warning or page overflow (e.g. 2 pages when 1 was requested), or if the Critic flags an omitted critical ATS keyword, the compiler's diagnostic output and structured critique are automatically injected back into Model 2 for immediate correction (up to 2 retries).

### 5. Multi-Provider Factory Architecture
Clean Strategy & Factory patterns decouple business logic from specific AI vendors:
* **DeepSeek:** `deepseek-reasoner` (R1) for JD reasoning, `deepseek-chat` (V3) for fast generation.
* **Anthropic:** `claude-3-7-sonnet` / `claude-3-5-sonnet` for natural human voice and Typst design.
* **OpenAI:** `gpt-4o`, `o3-mini` for structured generation.
* **Google:** `gemini-2.0-flash` for high-throughput batching.
* **Mock:** Deterministic mock provider for local unit testing without API costs.

---

## 📚 Architecture Decision Records (ADRs)

| Document | Title & Focus |
| :--- | :--- |
| [ADR 01](docs/01-architecture-and-llm-strategy.md) | **System Architecture & LLM Orchestration Strategy** (Multi-stage synthesis, fluid projection, multi-provider factory) |
| [ADR 02](docs/02-senior-career-templates-and-pdf-engine.md) | **Fluid Delegated Typst Document Synthesis & Self-Healing Engine** (Why static templates fail for 5–7 YOE, Typst advantages, self-healing loop) |
| [ADR 03](docs/03-quality-checker-and-scoring-rubric.md) | **Automated Quality Checker, Document Inspector & Self-Correction Feedback Loop** (5-pillar rubric, compiler diagnostics, closed loop) |
| [ADR 04](docs/04-api-and-be-jobseeker-integration.md) | **API Contract & `be-jobseeker` Integration** (REST endpoints, Typst compilation payloads, internal service auth) |

---

## 🛠️ API Quick Reference

| Method | Endpoint | Description |
| :--- | :--- | :--- |
| `POST` | `/api/v1/tailor` | **Full Pipeline:** Strategic generation + Fluid Typst design + Compiler + Quality audit |
| `POST` | `/api/v1/compile-typst` | **Direct Compiler:** Compiles raw Typst markup directly to PDF in < 25ms |
| `POST` | `/api/v1/inspect` | **Standalone Critic:** Scores any resume/Typst code against a JD with 5-pillar breakdown |
| `GET` | `/api/v1/models` | **Discovery:** Lists registered LLM providers, supported model roles, and compiler health |
| `GET` | `/health` | **Health Check:** Returns service uptime and compiler status |

---

## ⚡ Quickstart

### 1. Requirements
* Python 3.11+
* Typst CLI (`typst` on PATH or via python `typst` package)

### 2. Setup Virtual Environment
```bash
cd resume-builder
python -m venv venv
# On Windows:
.\venv\Scripts\activate
# On Linux/macOS:
source venv/bin/activate

pip install -r requirements.txt
```

### 3. Environment Configuration
Create a `.env` file from the example:
```env
PORT=8001
ENVIRONMENT=development
INTERNAL_API_KEY=sample_secret_key_123

# LLM Providers (Configure at least one)
DEEPSEEK_API_KEY=your_deepseek_api_key
ANTHROPIC_API_KEY=your_anthropic_api_key
OPENAI_API_KEY=your_openai_api_key

DEFAULT_STRATEGIST_PROVIDER=DEEPSEEK
DEFAULT_ARCHITECT_PROVIDER=ANTHROPIC
DEFAULT_CRITIC_PROVIDER=DEEPSEEK
```

### 4. Run Development Server
```bash
uvicorn main:app --reload --port 8001
```
Open [`http://localhost:8001/docs`](http://localhost:8001/docs) to access the interactive Swagger documentation.