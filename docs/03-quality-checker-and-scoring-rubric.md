# ADR 03: Automated Quality Checker & Self-Correction Feedback Loop

**Status:** Approved  
**Module:** Configurable LLM Judge / Critic & Scoring Rubric  

---

## 1. Overview & Motivation

To guarantee that every generated resume achieves high ATS shortlisting rates and impresses human hiring managers, the system employs an automated **Critic / Judge Agent** before generating any final PDF document.

The Checker inspects the candidate's tailored resume against the target Job Description (JD) using a **5-Pillar Rubric**. If the resume fails any critical checks, it automatically returns actionable critique to the Generator model in a closed-loop retry cycle.

---

## 2. The 5-Pillar Quality Rubric

```
                     Automated Quality Audit (100 Points Total)
 ┌───────────────────┬───────────────────┬───────────────────┬───────────────────┬───────────────────┐
 │   1. ATS Match    │  2. Metric Impact │  3. Human Tone    │ 4. Plausibility   │ 5. Page Budget    │
 │    (25 Points)    │    (25 Points)    │    (20 Points)    │    (20 Points)    │    (10 Points)    │
 ├───────────────────┼───────────────────┼───────────────────┼───────────────────┼───────────────────┤
 │ Hard skill keyword│ Google X-Y-Z      │ Zero AI cliches;  │ Grounded in real  │ Strict 1-page or  │
 │ density ≥ 80%     │ formula; scale &  │ active verbs;     │ career history;   │ 2-page layout     │
 │ coverage from JD  │ quantitative data │ natural human flow│ plausible tech ext│ line count budget │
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

### Pillar 5: Layout Budget & Line Count Constraint (Weight: 10%)
* **Rule:** The text volume must match the selected page target:
  * **1-Page Target:** Maximum 350–450 words (~28–34 total lines of bullet points across roles).
  * **2-Page Target:** Maximum 700–850 words (~55–65 total lines).
  * Prevents "1.2 page" awkward spillover into empty pages.

---

## 3. Pydantic Evaluation Schema

The Checker model returns a strictly typed JSON response:

```python
class CheckStatus(str, Enum):
    PASSED = "PASSED"
    FAILED = "FAILED"

class PillarEvaluation(BaseModel):
    score: int = Field(ge=0, le=25)
    status: CheckStatus
    feedback: str
    missing_elements: list[str] = []

class QualityAuditResult(BaseModel):
    overall_score: int = Field(ge=0, le=100)
    passed: bool
    ats_keyword_pillar: PillarEvaluation
    metric_density_pillar: PillarEvaluation
    human_tone_pillar: PillarEvaluation
    plausibility_pillar: PillarEvaluation
    layout_budget_pillar: PillarEvaluation
    critique_for_generator: str = Field(
        description="Actionable, prioritized prompt instructions for the generator to fix failing items"
    )
```

---

## 4. Closed-Loop Self-Correction Workflow

```python
async def generate_with_critic_loop(
    base_profile: BaseProfile,
    job_description: str,
    max_retries: int = 2,
    pass_threshold: int = 80
) -> tuple[TailoredResume, QualityAuditResult]:
    critique = None
    
    for attempt in range(max_retries + 1):
        # 1. Generate content (inject critique from previous run if any)
        tailored_resume = await generator.generate(
            base_profile=base_profile,
            job_description=job_description,
            critique=critique
        )
        
        # 2. Inspect with Checker model
        audit = await checker.audit(
            resume=tailored_resume,
            job_description=job_description
        )
        
        if audit.passed and audit.overall_score >= pass_threshold:
            return tailored_resume, audit
            
        # 3. Prepare critique for next iteration
        critique = audit.critique_for_generator
        logger.warning(f"Attempt {attempt + 1} scored {audit.overall_score}/100. Retrying with critique...")

    # Return best attempt if max retries exceeded
    return tailored_resume, audit
```
