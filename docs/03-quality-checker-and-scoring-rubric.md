# ADR 03: Automated Quality Checker, Document Inspector & Self-Correction Feedback Loop

**Status:** Approved  
**Module:** Configurable LLM Judge / Critic & Self-Healing Pipeline  
**Target:** 5-Pillar Resume Quality + Typst Document Layout Integrity  

---

## 1. Overview & Motivation

To guarantee that every generated resume achieves high ATS shortlisting rates and impresses human hiring managers, the system employs an automated **Critic / Judge Agent** combined with a **Typst Compiler Inspector** before returning any final document.

The pipeline performs two levels of inspection:
1. **Semantic Content & ATS Audit:** Audits the candidate's tailored resume against the target Job Description (JD) using a **5-Pillar Rubric**.
2. **Document Layout & Compiler Audit:** Validates that the synthesized Typst markup compiles cleanly (zero errors/warnings) and satisfies the exact page budget (1 or 2 pages).

If any check fails, actionable critique and compiler diagnostic logs are fed back into the Document Architect model in a closed-loop retry cycle.

---

## 2. The 5-Pillar Quality Rubric

```
                     Automated Quality Audit (100 Points Total)
 ┌───────────────────┬───────────────────┬───────────────────┬───────────────────┬───────────────────┐
 │   1. ATS Match    │  2. Metric Impact │  3. Human Tone    │ 4. Plausibility   │ 5. Page Budget    │
 │    (25 Points)    │    (25 Points)    │    (20 Points)    │    (20 Points)    │    (10 Points)    │
 ├───────────────────┼───────────────────┼───────────────────┼───────────────────┼───────────────────┤
 │ Hard skill keyword│ Google X-Y-Z      │ Zero AI cliches;  │ Grounded in real  │ Strict 1-page or  │
 │ density ≥ 80%     │ formula; scale &  │ active verbs;     │ career history;   │ 2-page fit; zero  │
 │ coverage from JD  │ quantitative data │ natural human flow│ plausible tech ext│ trailing overflow │
 └───────────────────┴───────────────────┴───────────────────┴───────────────────┴───────────────────┘
```

### Pillar 1: ATS Keyword & Competency Alignment (Weight: 25%)
* **Rule:** At least **80% of primary hard skills, frameworks, and architectural keywords** mentioned in the JD must appear naturally across the resume.
* **Checks:**
  * Primary tech stack explicitly categorized in the *Technical Skills* section.
  * Essential tools woven into the bullet points with contextual usage (not keyword stuffing).
  * Industry-standard abbreviations matched (e.g. "K8s" vs. "Kubernetes", "GCP" vs. "Google Cloud").

### Pillar 2: Google X-Y-Z Metric Density (Weight: 25%)
* **Rule:** At least **70% of all experience bullet points** must follow the Google X-Y-Z impact formula:
  $$\text{Accomplished [X], as measured by [Y], by doing [Z]}$$
* **Checks:**
  * Concrete numbers: Percentages (e.g., *"+35% throughput"*, *"-40% latency"*), Scale (e.g., *"10M+ daily active users"*, *"50TB daily ingest"*), Monetary impact (e.g., *"$120,000 annual cloud cost reduction"*), or Velocity (*"reduced release cycle from 2 weeks to 2 hours"*).
  * Passive duty statements (*"Responsible for developing backend features"*) are strictly rejected.

### Pillar 3: Human Tone & Anti-Cliché Audit (Weight: 20%)
* **Rule:** The resume must read as though crafted by an articulate human senior engineer, avoiding robotic AI language patterns.
* **Disallowed Clichés (Auto-fail triggers):**
  * *"Spearheaded revolutionary paradigms"*
  * *"Leveraged synergies to drive excellence"*
  * *"Passionate thought-leader with a proven track record"*
  * *"Testament to collaborative leadership"*
* **Required Voice:** Direct, punchy, confident technical prose utilizing strong action verbs (*Architected, Deployed, Benchmarked, Refactored, Accelerated, Scaled*).

### Pillar 4: Plausibility & Career Grounding (Weight: 20%)
* **Rule:** While projecting the candidate's capabilities fluidly, historical anchor facts must remain intact:
  * Company names and approximate tenures cannot be fabricated.
  * Academic degrees and institutions must match the candidate's master record.
  * Technology additions must be plausible extensions of their verified background (e.g., extending a Python/FastAPI engineer into Django or Flask is valid; inventing a PhD in Quantum Computing for a web engineer is rejected).

### Pillar 5: Page Budget & Typographic Integrity (Weight: 10%)
* **Rule:** The rendered Typst document must strictly honor the target page count:
  * **1-Page Target:** Rendered page count must be exactly `1`. If the Typst compiler outputs `page_count == 2`, this pillar fails automatically with zero points.
  * **2-Page Target:** Rendered page count must be exactly `2`. If it overflows to `3`, this pillar fails.
* **Checks:**
  * Clean vertical margins (no clipped footers).
  * Balanced vertical rhythm (headings, bullet spacing, tech tags).

---

## 3. Pydantic Evaluation & Compiler Schemas

```python
from enum import Enum
from typing import Optional
from pydantic import BaseModel, Field

class CheckStatus(str, Enum):
    PASSED = "PASSED"
    FAILED = "FAILED"

class PillarEvaluation(BaseModel):
    score: int = Field(ge=0, le=25)
    status: CheckStatus
    feedback: str
    missing_elements: list[str] = []

class CompilerDiagnostic(BaseModel):
    has_errors: bool
    returncode: int
    stderr: str = ""
    rendered_page_count: int = 1
    compilation_time_ms: float = 0.0

class QualityAuditResult(BaseModel):
    overall_score: int = Field(ge=0, le=100)
    passed: bool
    ats_keyword_pillar: PillarEvaluation
    metric_density_pillar: PillarEvaluation
    human_tone_pillar: PillarEvaluation
    plausibility_pillar: PillarEvaluation
    page_budget_pillar: PillarEvaluation
    compiler_diagnostic: Optional[CompilerDiagnostic] = None
    critique_for_generator: str = Field(
        description="Actionable prompt instructions for Model 2 / Model 1 to fix failing items"
    )
```

---

## 4. Closed-Loop Self-Healing Orchestration

```python
async def orchestrate_fluid_synthesis(
    base_profile: BaseProfile,
    job_description: str,
    target_pages: int = 1,
    pass_threshold: int = 85,
    max_retries: int = 2
) -> tuple[str, bytes, QualityAuditResult]:
    """
    Executes the full fluid synthesis with compiler diagnostics and critic feedback.
    Returns: (typst_markup, pdf_bytes, quality_audit)
    """
    # Stage 1: Strategist crafts content + styling intent
    strategic_content = await strategist_model.generate_strategy(
        base_profile=base_profile,
        job_description=job_description
    )

    critique = None
    compiler_diag = None

    for attempt in range(max_retries + 1):
        # Stage 2: Document Architect synthesizes fluid Typst markup
        typst_markup = await architect_model.generate_typst_markup(
            strategic_content=strategic_content,
            target_pages=target_pages,
            critique=critique,
            previous_compiler_error=compiler_diag.stderr if compiler_diag else None
        )

        # Stage 3: Fast Typst Compiler execution
        compile_result = await typst_compiler.compile(typst_markup)
        
        # If compilation failed outright (syntax error)
        if not compile_result.success:
            logger.warning(f"Typst compilation failed on attempt {attempt + 1}: {compile_result.stderr}")
            compiler_diag = compile_result.diagnostic
            critique = f"Typst compiler error at line {compile_result.line}: {compile_result.stderr}. Please fix syntax."
            continue

        # If page count overflowed requested target
        if compile_result.page_count != target_pages:
            logger.warning(f"Page overflow: Expected {target_pages}, got {compile_result.page_count}")
            compiler_diag = compile_result.diagnostic
            critique = (
                f"Page budget violation: Document rendered as {compile_result.page_count} pages but target is strictly {target_pages}. "
                f"Reduce font size by 0.3pt and tighten vertical spacing to fit strictly on {target_pages} page(s)."
            )
            continue

        # Stage 4: Semantic Quality & ATS Critic
        audit = await critic_model.audit(
            resume_content=strategic_content,
            job_description=job_description,
            typst_markup=typst_markup,
            rendered_pages=compile_result.page_count,
            target_pages=target_pages
        )

        if audit.passed and audit.overall_score >= pass_threshold:
            return typst_markup, compile_result.pdf_bytes, audit

        # Feed critique into next iteration
        critique = audit.critique_for_generator
        compiler_diag = compile_result.diagnostic
        logger.warning(f"Attempt {attempt + 1} scored {audit.overall_score}/100. Retrying with critique...")

    # Return best attempt if max retries exceeded
    return typst_markup, compile_result.pdf_bytes, audit
```