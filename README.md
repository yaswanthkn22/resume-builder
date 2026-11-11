# Resume Builder Microservice (`resume-builder`)

High-performance internal AI service for the **Reverse Recruiting as a Service** platform (`be-jobseeker`).

Generates **ATS-optimized, human-sounding, metric-dense tailored resumes** for experienced technical candidates (averaging **5 to 7 years of professional experience**) by semantically projecting candidate capabilities against target Job Descriptions (JDs).

Built with **Python 3.11+**, **FastAPI**, **Pydantic v2**, **Multi-Provider LLM Factory Architecture**, and **Typst** deterministic PDF compilation.

---

## 🏛️ System Architecture & Workflow Pipeline

```
  Job Description (JD) + Fluid Candidate Profile
                         │
                         ▼
┌─────────────────────────────────────────────────────────────┐
│ 1. Semantic JD Decomposition (Strategist Prompt)            │  <-- Frontier Reasoning Model
│ • Extracts core competencies & implicit architectural needs │     (DeepSeek-R1 / o3-mini)
│ • Identifies seniority signals & primary ATS keywords       │
└──────────────────────────────┬──────────────────────────────┘
                               │
                               ▼
┌─────────────────────────────────────────────────────────────┐
│ 2. Human-Touch Structured Generation                        │  <-- Frontier Copywriter Model
│ • Strict Pydantic JSON schema output                        │     (Claude 3.5 Sonnet / DeepSeek-V3)
│ • Google X-Y-Z metric formula (Accomplished X by doing Y)   │
│ • Fluid projection: Assumes candidate is capable of role    │
└──────────────────────────────┬──────────────────────────────┘
                               │
                               ▼
┌─────────────────────────────────────────────────────────────┐
│ 3. Automated Quality & ATS Checker (Critic Agent)           │  <-- Evaluation Rubric (100 Pts)
│ • Pillar 1: ATS Keyword Coverage (≥ 80% critical match)     │
│ • Pillar 2: Metric Density (≥ 70% bullets quantified)       │
│ • Pillar 3: Human Tone Audit (Zero AI cliches)              │
│ • Pillar 4: Plausibility & Career Grounding                 │
│ • Pillar 5: Page Length Budget (1-page or 2-page fit)       │
└──────────────────────────────┬──────────────────────────────┘
                               │
               ┌───────────────┴───────────────┐
          [Fails Checks]                  [Passes All]
               │                               │
               ▼                               ▼
    Critique Feedback Loop           ┌─────────────────────────────────────────┐
    (Max 2 automated retries)        │ 4. Deterministic PDF Engine (Typst)     │
                                     │ • senior_tech_lead / executive / modern │
                                     │ • 100% selectable vector text           │
                                     │ • Flawless ATS parser compatibility     │
                                     └─────────────────────────────────────────┘
```

---

## 💎 Key Engineering Principles & Decisions

### 1. Frontier Models Over Two-Tier Degradation
Rather than having a cheap model rewrite resume content, the **Frontier Model generates the final structured copy directly**. At ~800 output tokens per resume, API costs are negligible (~$0.005 to $0.02 / resume), while the human nuance, active verbs, and quantitative density remain elite.

### 2. Fluid Base Resume Projection
Our candidates possess 5 to 7 years of deep engineering background. The base profile serves as a **fluid factual reference**, not a rigid cage. The AI strategically reframes historical systems, highlights matching architectural paradigms, and projects the candidate as the natural fit for the role.

### 3. Senior Career Templates (5 to 7 YOE Focus)
Generic junior 1-column templates (like classic Jake's Resume) fail for senior engineers because they cannot represent **internal promotions**, waste vertical space on education, and lack **Grouped Technical Competencies** blocks. We provide 3 dedicated senior templates:
* **`senior_tech_lead`:** High-density single-column with promotion timelines, architectural tag chips, and Google X-Y-Z impact bullets.
* **`executive_architect`:** Emphasizes business outcomes ($ saved, revenue unlocked) and system-wide SLAs (99.99% uptime, latency p99).
* **`modern_senior`:** Clean modern Grotesk typography with adaptive 1-page or 2-page pagination.

### 4. Deterministic PDF Rendering Over Generative LaTeX
LLMs **never** output raw PDF bytes or arbitrary LaTeX. The LLM outputs verified Pydantic JSON, which is compiled deterministically through **Typst** in **< 30 milliseconds** with guaranteed 100% selectable text, zero syntax errors, and zero margin breaks.

### 5. Multi-Provider Factory Architecture
Clean Strategy & Factory patterns decouple business logic from specific AI vendors:
* **DeepSeek:** `deepseek-reasoner` (R1) for JD decomposition, `deepseek-chat` (V3) for generation.
* **Anthropic:** `claude-3-5-sonnet` / `claude-3-7-sonnet` for natural human voice.
* **OpenAI:** `gpt-4o`, `o3-mini` for structured JSON adherence.
* **Google:** `gemini-2.0-flash` for high-throughput batching.
* **Mock:** Deterministic mock provider for local unit testing without API costs.

---

## 📚 Architecture Decision Records (ADRs)

| Document | Title & Focus |
| :--- | :--- |
| [ADR 01](docs/01-architecture-and-llm-strategy.md) | **System Architecture & LLM Orchestration Strategy** (Frontier reasoning, fluid projection, multi-provider factory) |
| [ADR 02](docs/02-senior-career-templates-and-pdf-engine.md) | **Senior Career Resume Templates & Deterministic PDF Engine** (5–7 YOE anatomy, Typst vs Weasyprint, ATS rules) |
| [ADR 03](docs/03-quality-checker-and-scoring-rubric.md) | **Automated Quality Checker & Self-Correction Feedback Loop** (5-pillar rubric, Critic agent, iterative refinement) |
| [ADR 04](docs/04-api-and-be-jobseeker-integration.md) | **API Contract & `be-jobseeker` Integration** (REST endpoints, JSON schemas, internal service auth) |

---

## 🛠️ API Quick Reference

| Method | Endpoint | Description |
| :--- | :--- | :--- |
| `POST` | `/api/v1/tailor` | **Full Pipeline:** Strategic generation + Quality audit + Typst PDF compilation |
| `POST` | `/api/v1/inspect` | **Standalone Critic:** Scores any resume against a JD with 5-pillar breakdown |
| `POST` | `/api/v1/render` | **Standalone Compiler:** Compiles verified JSON into PDF using chosen template |
| `GET` | `/api/v1/models` | **Discovery:** Lists registered LLM providers and available templates |
| `GET` | `/health` | **Health Check:** Returns service uptime and model availability |

---

## ⚡ Quickstart

### 1. Requirements
* Python 3.11+
* Typst CLI (or Docker container)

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

DEFAULT_GENERATOR_PROVIDER=DEEPSEEK
DEFAULT_CRITIC_PROVIDER=DEEPSEEK
```

### 4. Run Development Server
```bash
uvicorn main:app --reload --port 8001
```
Open [`http://localhost:8001/docs`](http://localhost:8001/docs) to access the interactive Swagger documentation.
