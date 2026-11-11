# ADR 01: System Architecture & LLM Orchestration Strategy

**Status:** Approved  
**Service:** Resume Builder Internal Microservice (`resume-builder`)  
**Target Stack:** Python 3.11+, FastAPI, Pydantic v2, Multi-Provider LLM Factory  

---

## 1. Context & Business Problem

In the **Reverse Recruiting as a Service** platform (`be-jobseeker`), human agents apply for hundreds of high-paying jobs on behalf of registered job seekers. Candidates on our platform average **5 to 7 years of professional experience** (Mid-Level, Senior Engineers, and Tech Leads).

### The Core Challenge
1. **Generic Resumes Get Filtered:** Applying with a static, generic resume results in low ATS parse scores and recruiter rejections because candidate resumes don't align with the specific phrasing, required competencies, and tech stack priorities of individual Job Descriptions (JDs).
2. **Fluid Base Resume Philosophy:** Our candidates are top-tier engineers capable of handling complex challenges. The candidate's registered profile / base resume is a **fluid reference of historical fact**, not a rigid constraint. The model must **semantically project** the candidate's real capabilities into the target role, highlighting relevant architectural patterns, domain expertise, and accomplishments.
3. **The Anti-Hallucination Guardrail:** While the resume must be aggressively tailored, it must remain **grounded in plausibility**—preserving actual company tenures, genuine degree credentials, and credible technology extensions.

---

## 2. Key Architectural Decisions

### Decision 1: Single-Tier Frontier Model for Content Generation
* **Context:** We evaluated whether to use a frontier model for strategy and a cheaper model for drafting.
* **Decision:** We use a **Frontier Reasoning / Frontier Generation Model** (e.g., DeepSeek-R1 / V3, Anthropic Claude 3.5 Sonnet, OpenAI GPT-4o / o3-mini) directly for content tailoring.
* **Rationale:**
  * Cheaper models introduce robotic AI clichés (*"spearheaded synergies"*, *"leveraged paradigms"*), which recruiters instantly reject.
  * A tailored resume is only ~700–900 output tokens. At modern API pricing ($0.55/M to $3.00/M), generating a resume with a frontier model costs less than **$0.005 to $0.02** (₹0.40 to ₹1.60), which is negligible relative to platform subscription fees (₹2,999 to ₹4,999).
  * Direct generation preserves nuanced, metric-dense phrasing using the **Google X-Y-Z formula** (*"Accomplished [X], as measured by [Y], by doing [Z]"*).

### Decision 2: Generator-Critic (Actor-Judge) Pattern with Self-Correction
* **Architecture:** Content generation is orchestrated in a closed-loop feedback pipeline:
  1. **Stage 1 (Strategist):** Deep semantic breakdown of the JD to extract must-have hard skills, implicit architectural requirements, seniority cues, and domain taxonomy.
  2. **Stage 2 (Generator):** Frontier model generates structured resume JSON conforming to strict Pydantic models.
  3. **Stage 3 (Critic / Checker):** An independent evaluator model inspects the resume against a strict 5-pillar checklist (ATS keyword density, metric presence, tone authenticity, length constraints).
  4. **Stage 4 (Self-Correction):** If the score is below the acceptance threshold, structured critique is fed back to the Generator for iterative refinement (up to 2 retries).

```
┌────────────────────┐
│ Job Description +  │
│ Fluid Base Profile │
└─────────┬──────────┘
          │
          ▼
┌──────────────────────────────────────────────┐
│ Stage 1: Semantic Extraction (Strategist)    │
│ • Hard skills & primary ATS keywords         │
│ • Architectural scope & seniority level      │
└─────────────────────┬────────────────────────┘
                      │
                      ▼
┌──────────────────────────────────────────────┐
│ Stage 2: Content Generation (Frontier LLM)   │ ◄──────────┐
│ • Output strict Pydantic JSON schema         │            │
│ • Bullet points in Google X-Y-Z formula      │            │ Retry with
└─────────────────────┬────────────────────────┘            │ Critique
                      │                                     │ (Max 2x)
                      ▼                                     │
┌──────────────────────────────────────────────┐            │
│ Stage 3: Automated Quality Checker (Critic)  │            │
│ • 1. ATS keyword match (≥ 80% critical)     │            │
│ • 2. Metric density (≥ 70% bullets measured) │            │
│ • 3. Human tone audit (Zero AI clichés)      │            │
│ • 4. Page length budget (1 or 2 pages)       │            │
└─────────────────────┬────────────────────────┘            │
                      │                                     │
           [Passed Evaluation?]                             │
             /            \                                 │
           YES             NO ──────────────────────────────┘
            │
            ▼
┌──────────────────────────────────────────────┐
│ Stage 4: Deterministic PDF Engine            │
│ • Typst / Weasyprint ATS templates           │
│ • 100% selectable vector text                │
└──────────────────────────────────────────────┘
```

### Decision 3: Multi-Provider Strategy & Factory Pattern
* **Architecture:** The service abstracts all LLM calls behind an `ILLMProvider` interface.
* **Supported Providers:**
  1. `DeepSeekProvider` (DeepSeek-R1 for deep reasoning, DeepSeek-V3 for fast generation)
  2. `AnthropicProvider` (Claude 3.5 / 3.7 Sonnet for elite human-sounding copywriting)
  3. `OpenAIProvider` (GPT-4o, o3-mini)
  4. `GeminiProvider` (Gemini 2.0 Flash / Pro)
  5. `MockLLMProvider` (Local deterministic mock for CI/CD and unit tests without API charges)
* **Configuration:** Providers are resolved dynamically via `LLMProviderFactory` through request headers or environment variables (`DEFAULT_GENERATOR_MODEL`, `DEFAULT_CHECKER_MODEL`).

### Decision 4: Deterministic PDF Rendering Over Generative Rendering
* **Decision:** LLMs NEVER generate raw PDF bytes or arbitrary LaTeX directly.
* **Rationale:** Generative PDF/LaTeX frequently breaks compiler syntax, creates unclosed tags, clips margins, or causes awkward 1.2-page overflows. Instead, the LLM outputs verified structured JSON, which is compiled deterministically through **Typst** or **HTML+CSS/Weasyprint** templates.

---

## 3. Technology Stack

* **Programming Language:** Python 3.11+
* **Web Framework:** FastAPI (Async, Pydantic v2 validation, OpenAPI interactive docs)
* **Data Validation:** Pydantic v2 (Strict typing, regex validation, JSON Schema generation)
* **LLM Integration:** Official SDKs (`anthropic`, `openai`, `google-genai`) with unified fallback options
* **PDF Compilation Engine:** Typst (lightning-fast, modern LaTeX replacement) with HTML/Weasyprint fallback
* **Templating:** Jinja2 (for prompt templates and document layouts)
