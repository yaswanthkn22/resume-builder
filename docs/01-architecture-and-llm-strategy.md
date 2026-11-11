# ADR 01: System Architecture & LLM Orchestration Strategy

**Status:** Approved  
**Service:** Resume Builder Internal Microservice (`resume-builder`)  
**Target Stack:** Python 3.11+, FastAPI, Pydantic v2, Multi-Provider LLM Factory, Typst  

---

## 1. Context & Business Problem

In the **Reverse Recruiting as a Service** platform (`be-jobseeker`), human agents apply for hundreds of high-paying jobs on behalf of registered job seekers. Candidates on our platform average **5 to 7 years of professional experience** (Mid-Level, Senior Engineers, and Tech Leads).

### The Core Challenge
1. **Generic Resumes Get Filtered:** Applying with a static, generic resume results in low ATS parse scores and recruiter rejections because candidate resumes don't align with the specific phrasing, required competencies, and tech stack priorities of individual Job Descriptions (JDs).
2. **Fluid Base Resume Philosophy:** Our candidates are top-tier engineers capable of handling complex challenges. The candidate's registered profile / base resume is a **fluid reference of historical fact**, not a rigid constraint. The model must **semantically project** the candidate's real capabilities into the target role, highlighting relevant architectural patterns, domain expertise, and accomplishments.
3. **Rigid Templates Fail for 5–7 YOE:** Senior candidates have non-uniform career milestones (e.g. internal promotions, patents, open-source libraries, architectural RFCs, management transitions) that cannot be shoehorned into rigid static templates.
4. **The Anti-Hallucination Guardrail:** While the resume must be aggressively tailored and fluidly presented, it must remain **grounded in plausibility**—preserving actual company tenures, genuine degree credentials, and credible technology extensions.

---

## 2. Key Architectural Decisions

### Decision 1: Delegated Multi-Stage LLM Synthesis Pipeline
* **Context:** We evaluated whether a single prompt could write content, format layout, and produce a flawless document, or if responsibilities should be specialized.
* **Decision:** We adopt a **Delegated Multi-Stage LLM Synthesis Pipeline**:
  * **Stage 1 (Career Strategist & Content Writer):** Frontier reasoning model (e.g. DeepSeek-R1, Claude 3.7 Sonnet, GPT-4o) extracts JD semantics, maps candidate fluid background, crafts authoritative Google X-Y-Z bullet points, and issues high-level styling and density directives.
  * **Stage 2 (Document Architect & Typographic Designer):** High-precision code/markup model (e.g. Claude 3.5 Sonnet, DeepSeek-V3, GPT-4o) receives the structured content and dynamically writes complete, fluid **Typst markup (`.typ`)** tailored to the candidate's career story and company culture.
  * **Stage 3 (Deterministic Compiler):** Native Typst compiler compiles the code to a pristine, vector-grade ATS PDF in under 25ms.
  * **Stage 4 (Critic & Quality Inspector):** Evaluates the resume against our 5-pillar rubric and inspects compiler diagnostics.

```
┌────────────────────┐
│ Job Description +  │
│ Fluid Base Profile │
└─────────┬──────────┘
          │
          ▼
┌──────────────────────────────────────────────┐
│ Stage 1: Career Strategist (Frontier LLM)    │
│ • Deep semantic extraction of JD & stack     │
│ • Google X-Y-Z metric bullet points          │
│ • Content hierarchy & styling intent         │
└─────────────────────┬────────────────────────┘
                      │ Structured Content + Styling Intent
                      ▼
┌──────────────────────────────────────────────┐
│ Stage 2: Document Architect (Typist LLM)     │ ◄──────────┐
│ • Synthesizes complete, fluid Typst code     │            │
│ • Custom layout (promotions, projects, tags) │            │ Retry with
│ • Strict line budgeting & typographic rhythm │            │ Critique &
└─────────────────────┬────────────────────────┘            │ Compiler
                      │ Fluid Typst Source (.typ)           │ Diagnostics
                      ▼                                     │ (Max 2x)
┌──────────────────────────────────────────────┐            │
│ Stage 3: Deterministic Typst Compiler        │            │
│ • Compiles to PDF in < 25ms                  │            │
│ • Captures stdout/stderr diagnostics         │            │
│ • Computes exact rendered page count         │            │
└─────────────────────┬────────────────────────┘            │
                      │                                     │
           [Compilation Successful?]                        │
              /            \                                │
            YES             NO ─────────────────────────────┤
             │                                              │
             ▼                                              │
┌──────────────────────────────────────────────┐            │
│ Stage 4: Automated Quality Critic (Inspector)│            │
│ • 1. ATS keyword match (≥ 80% critical)      │            │
│ • 2. Metric density (≥ 70% bullets measured) │            │
│ • 3. Human tone audit (Zero AI clichés)      │            │
│ • 4. Page length budget (Strict 1 or 2 pages)│            │
└─────────────────────┬────────────────────────┘            │
                      │                                     │
           [Passed Evaluation?]                             │
              /            \                                │
            YES             NO ─────────────────────────────┘
             │
             ▼
┌──────────────────────────────────────────────┐
│ Return Final Tailored Artifacts              │
│ • Pristine Vector PDF (Base64 / Binary)      │
│ • Synthesized Typst Source Code              │
│ • Quality Audit Report (Score 0-100)         │
└──────────────────────────────────────────────┘
```

### Decision 2: Typst as the Universal Fluid Document Language
* **Decision:** LLMs generate **Typst code**, NEVER raw PDF binary or brittle HTML/LaTeX.
* **Rationale:**
  * Typst syntax is intuitive and markdown-like, allowing modern LLMs to generate it with near-zero syntax errors.
  * Compiles in **15–30ms** compared to 2–4 seconds for LaTeX or Puppeteer.
  * Outputs 100% selectable vector text streams with compliant UTF-8 encoding that ATS parsers (Workday, Greenhouse, Lever, Taleo) read seamlessly.
  * Provides native programmable page control (`#page(paper: "us-letter", margin: (...))`, `#grid`, dynamic vertical spacing) ensuring strict single-page or two-page enforcement without layout spills.

### Decision 3: Multi-Provider Strategy & Factory Pattern
* **Architecture:** The service abstracts all LLM calls behind an `ILLMProvider` interface.
* **Supported Providers:**
  1. `DeepSeekProvider` (DeepSeek-R1 for reasoning/strategy, DeepSeek-V3 for fast Typst code generation)
  2. `AnthropicProvider` (Claude 3.7 Sonnet for reasoning, Claude 3.5 Sonnet for elite copywriting and Typst design)
  3. `OpenAIProvider` (GPT-4o, o3-mini)
  4. `GeminiProvider` (Gemini 2.0 Flash / Pro)
  5. `MockLLMProvider` (Local deterministic mock for CI/CD and unit tests without API charges)
* **Configuration:** Providers are resolved dynamically via `LLMProviderFactory` through request options or environment variables (`DEFAULT_STRATEGIST_PROVIDER`, `DEFAULT_ARCHITECT_PROVIDER`, `DEFAULT_CRITIC_PROVIDER`).

### Decision 4: Closed-Loop Self-Healing Error Recovery
* **Self-Healing Loop:** If the Typst compiler outputs a syntax error or the Critic detects layout spillage / missing ATS keywords, the stdout/stderr diagnostics and structured critique are automatically injected into a self-healing retry prompt for Model 2 (max 2 retries).
* **Guaranteed Reliability:** Ensures that transient markup issues or formatting oversights are resolved autonomously without human intervention.

---

## 3. Technology Stack

* **Programming Language:** Python 3.11+
* **Web Framework:** FastAPI (Async, Pydantic v2 validation, OpenAPI interactive docs)
* **Data Validation:** Pydantic v2 (Strict typing, regex validation, JSON Schema generation)
* **LLM Integration:** Official SDKs (`anthropic`, `openai`, `google-genai`, `httpx` for DeepSeek) with unified factory interface
* **Document Compilation Engine:** Typst CLI / Python bindings (high-speed native compiler)
* **Templating / Prompts:** Jinja2 (for system and critic prompts)