# ADR 02: Fluid Delegated Typst Document Synthesis & Self-Healing Engine

**Status:** Approved  
**Focus:** Fluid Document Architecture for Candidates with 5 to 7 Years of Professional Experience (Senior / Lead Engineers)  
**Supersedes:** Static Template Slot-Filling Approach  

---

## 1. The Core Pivot: Why Static Templates Fail for Senior Candidates

In traditional resume builders, candidate data is forced into rigid, static template files (e.g. Jinja2/HTML or fixed LaTeX templates with predefined slots). For candidates with **5 to 7 years of professional experience**, this static approach creates fatal friction:

1. **Inability to Adapt to Heterogeneous Career Highlights:**
   * One senior engineer has 2 promotions at a single company (*SWE II ➔ Senior ➔ Tech Lead*), requiring a nested timeline layout.
   * Another engineer has 3 open-source libraries, 2 patents, and extensive system design RFCs.
   * A third engineer is transitioning from IC to Engineering Manager and needs dual-track emphasis on architectural SLAs and team mentorship.
   * *Static templates either overflow, clip content, or leave awkward white spaces because their box constraints are immutable.*
2. **The "1.2 Page" Layout Spillage Disaster:**
   * In fixed templates, adding one impactful bullet point pushes 3 lonely lines onto a second page. Recruiters view trailing orphan pages as sloppy.
3. **Loss of Company Cultural Context:**
   * A resume for a Series-A infrastructure startup demands a compact, code-forward, high-density presentation (e.g., terminal-like clean sans, prominent tech tags).
   * A resume for an enterprise bank or healthcare giant requires a clean, authoritative executive presentation with prominent regulatory and compliance impact.

> **Architectural Decision:** **Abandon rigid static templates.**  
> Delegate document structure, typography, and styling dynamically to **Model 2 (The Typst Document Architect)**, which writes complete, fluid **Typst markup** tailored uniquely to each candidate's career narrative and target job requirements.

---

## 2. The Fluid Delegated Document Synthesis Pipeline

Instead of a single model doing everything or forcing JSON into static HTML, the generation is split cleanly across specialized stages:

```
┌─────────────────────────────────────────────────────────────┐
│ Candidate Base Profile (Fluid) + Job Description (Target)   │
└──────────────────────────────┬──────────────────────────────┘
                               │
                               ▼
┌─────────────────────────────────────────────────────────────┐
│ Stage 1: Career Strategist & Content Writer (Frontier LLM)  │
│ Model: DeepSeek-R1 / Claude 3.7 Sonnet / GPT-4o             │
│ • Semantically dissects Job Description & implicit needs    │
│ • Generates Google X-Y-Z metric bullet points               │
│ • Determines content hierarchy & "Styling Intent" directives│
└──────────────────────────────┬──────────────────────────────┘
                               │ Structured Content +
                               │ Styling Intent Directive
                               ▼
┌─────────────────────────────────────────────────────────────┐
│ Stage 2: Document Architect & Typographic Designer (LLM)    │
│ Model: Claude 3.5 Sonnet / DeepSeek-V3 / GPT-4o             │
│ • Synthesizes complete, fluid Typst markup (.typ)           │
│ • Designs custom layout matching candidate career shape     │
│ • Enforces strict page budgeting & vertical spacing rhythm   │
└──────────────────────────────┬──────────────────────────────┘
                               │ Fluid Typst Source Code (.typ)
                               ▼
┌─────────────────────────────────────────────────────────────┐
│ Stage 3: Deterministic Typst Compiler (CLI / Native C++)    │
│ • Compiles .typ source code to vector PDF in < 25ms         │
│ • Emits syntax diagnostics (stderr) & exact page count      │
└──────────────────────────────┬──────────────────────────────┘
                               │
               ┌───────────────┴───────────────┐
         [Compile Error /                [Compile OK]
          Overflow / Critic Fail]              │
               │                               ▼
               │                ┌─────────────────────────────┐
               │                │ Stage 4: Automated Quality  │
               │                │ Critic & ATS Inspector      │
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

## 3. Why Typst is the Universal Fluid Document Language

We evaluated HTML/Weasyprint, LaTeX, and Typst for dynamic code generation by LLMs:

| Metric | Typst | LaTeX | HTML / CSS (Weasyprint / Puppeteer) |
| :--- | :--- | :--- | :--- |
| **LLM Generation Reliability** | **Exceptional** (Clean syntax like Markdown + Python; zero arcane macro errors) | **Poor** (Frequent missing brackets, unclosed math environments, package collisions) | **Moderate** (Complex CSS paged-media bugs, brittle page-break rules) |
| **Compilation Speed** | **15 – 30 milliseconds** | 1,500 – 4,000 milliseconds | 1,200 – 3,500 milliseconds |
| **ATS Parseability** | **100% compliant** (True vector text stream, UTF-8 encoded) | High (if packages configured correctly) | Variable (often parses as fragmented DOM text) |
| **Page Budget Precision** | **Exact** (Native `#page(paper: "a4", margin: (...))` and `#v(1fr)` dynamic distribution) | Good but requires complex geometry packages | Brittle (CSS print engines frequently clip margins) |
| **Resource Footprint** | Single lightweight native binary (~20MB) | Bulky TeX Live distribution (4GB+) | Requires Chromium or large Python Cairo stacks |

### Typst Markup Anatomy Generated by Model 2
Model 2 generates self-contained Typst code utilizing modular function definitions:

```typst
#set page(
  paper: "us-letter",
  margin: (x: 1.5cm, top: 1.4cm, bottom: 1.4cm)
)
#set text(
  font: ("Inter", "Helvetica", "Arial"),
  size: 9.8pt,
  fill: rgb("#111827"),
  spacing: 120%
)
#set par(justify: true, leading: 0.55em)

// Reusable Section Header Function
#let section_heading(title) = {
  v(8pt)
  text(size: 11.5pt, weight: "bold", fill: rgb("#0f172a"), upper(title))
  v(-3pt)
  line(length: 100%, stroke: 0.75pt + rgb("#cbd5e1"))
  v(4pt)
}

// Reusable Role Block with Promotion Progression
#let experience_item(company, location, role_title, dates, bullets) = {
  grid(
    columns: (1fr, auto),
    text(weight: "bold", size: 10.2pt, company),
    text(style: "italic", fill: rgb("#475569"), location)
  )
  grid(
    columns: (1fr, auto),
    text(weight: "medium", style: "italic", fill: rgb("#1e293b"), role_title),
    text(style: "italic", fill: rgb("#64748b"), dates)
  )
  v(2pt)
  for b in bullets [
    - #eval(b, mode: "markup")
  ]
  v(4pt)
}

// Document Content Synthesized Dynamically...
```

---

## 4. Typographic & ATS Invariants Enforced in Generation Prompts

While Model 2 has creative freedom to structure the layout dynamically, the system prompt enforces strict **ATS and Typographic Invariants**:

1. **Linear Parsing Order:**
   * Parsers read text left-to-right, top-to-bottom. Multi-column layouts for core employment history are forbidden. A single-column or linear flow is guaranteed.
2. **Recognized Standard Section Headings:**
   * Section headings must map directly to ATS standard taxonomies: `SUMMARY` / `PROFESSIONAL SUMMARY`, `TECHNICAL SKILLS` / `CORE COMPETENCIES`, `PROFESSIONAL EXPERIENCE`, `EDUCATION`, and optional `SELECTED PROJECTS` / `CERTIFICATIONS`.
3. **Dynamic Page Budgeting:**
   * If the target is **1 Page**: Model 2 is instructed to use a compact font size (`9.5pt` to `10pt`), compact vertical spacing (`#v(4pt)` to `#v(6pt)`), and limit total bullet items to ~24–28 lines.
   * If the target is **2 Pages**: Model 2 expands line height, allocates room for detailed architectural systems and project deep-dives, and targets 50–60 lines without trailing orphans.
4. **Machine-Readable Metadata:**
   * All links (GitHub, LinkedIn, Portfolio) are embedded using `#link("url")[display_text]` with plain-text fallback, ensuring parsers can extract the raw URLs without optical character recognition.

---

## 5. The Self-Healing Compilation & Quality Loop

```
┌────────────────────────────────────────────────────────┐
│ Model 2 Generates Typst Code                           │
└───────────────────────────┬────────────────────────────┘
                            │
                            ▼
┌────────────────────────────────────────────────────────┐
│ Execute Typst Compiler: typst compile input.typ output.pdf
└───────────────────────────┬────────────────────────────┘
                            │
               ┌────────────┴────────────┐
         [Process Returncode != 0]   [Returncode == 0]
               │                         │
               ▼                         ▼
   ┌───────────────────────┐   ┌─────────────────────────┐
   │ Compiler Error Parser │   │ Page Count Inspector    │
   │ Extracts line numbers │   │ & Quality Critic Model  │
   │ & compiler diagnostic │   └────────────┬────────────┘
   └───────────┬───────────┘                │
               │               ┌────────────┴────────────┐
               │         [Page Count > Target   [Passed All
               │          or Score < 85/100]     Checks]
               │               │                    │
               ▼               ▼                    ▼
   ┌─────────────────────────────────────┐   ┌───────────┐
   │ Self-Correction Prompt Injection    │   │  Success  │
   │ "The Typst compiler emitted: [...]  │   │  Return   │
   │ Fix the markup and return valid code│   │  PDF bytes│
   └───────────────────┬─────────────────┘   └───────────┘
                       │
                       ▼
              Retry with Model 2
```

### Automated Error Recovery Strategies:
1. **Typst Syntax Diagnostic:** If a special character (e.g. raw `#`, `_`, or unescaped `$`) causes a compilation error, the compiler's exact line, column, and error message are fed back to Model 2 for instant repair.
2. **Page Count Overflow:** If the compiler outputs 2 pages when 1 page was requested, the self-healing prompt directs Model 2: *"Document generated 2 pages instead of 1. Reduce font size by 0.3pt, reduce vertical spacing `#v()` by 2pt, and tighten bullet wording to fit strictly within 1 page."*
3. **Critic Scoring Deficit:** If the Critic flags that a critical keyword from the JD (e.g., *Kafka Partitioning*) was omitted in the Typst bullet points, Model 2 updates the relevant experience item while maintaining visual balance.

This guarantees that **no manual human intervention is required** to fix broken code or page spillover.