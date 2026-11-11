# ADR 02: Senior Career Resume Templates & Deterministic PDF Engine

**Status:** Approved  
**Focus:** Tailoring for Candidates with 5 to 7 Years of Professional Experience (Senior / Lead Engineers)  

---

## 1. Analysis: Are Generic Junior Templates (e.g. Jake's Resume) Enough for 5–7 YOE?

> **Verdict:** **No, generic junior templates are insufficient on their own for 5–7 YOE senior candidates.**  
> While classic 1-column layouts (like Jake's Resume) are loved by ATS scanners, their layout structure was fundamentally designed for new grads and junior developers with 1–2 jobs. Using them without modification for a 5–7 YOE candidate creates severe limitations.

### Key Deficiencies of Junior Templates for Experienced Candidates:
1. **Inability to Represent Role Promotions / Career Progression:**
   * Experienced candidates often spent 3–4 years at a company and received promotions (e.g., joined as *Software Engineer II* ➔ promoted to *Senior Software Engineer* ➔ promoted to *Tech Lead*).
   * Junior templates treat each job as a flat single entry, forcing engineers to repeat company headers or misrepresent their trajectory.
2. **Lack of Executive Pitch & Architectural Competencies Section:**
   * A junior resume starts with Education. A senior resume must **never** lead with Education.
   * A senior resume must immediately establish authority via a **2–3 line Executive Impact Summary** and a **Grouped Core Technical Competencies** block (e.g., *Distributed Systems Architecture*, *Cloud Infrastructure & Cost Optimization*, *Data Streaming Pipelines*).
3. **Information Density & Section Hierarchy:**
   * Candidates with 5–7 YOE have led cross-functional projects, driven RFCs, improved system reliability, and mentored junior talent.
   * Standard templates squash all technologies into an unorganized, comma-separated paragraph at the bottom that recruiters skip.
4. **The 1-Page vs. 2-Page Dilemma:**
   * A 5–7 YOE candidate with deep, high-impact accomplishments can justify either a high-density **1-page executive summary** or a balanced **2-page detailed technical resume**. Junior templates break down visually when extended to 2 pages.

---

## 2. The 3 Senior Career Templates Engineered for 5–7 YOE

We provide three dedicated, production-tested templates designed specifically for Mid-to-Senior, Tech Lead, and Staff-level technical profiles:

### Template 1: `senior_tech_lead` (Primary Workhorse)
* **Target Roles:** Senior Software Engineer, Tech Lead, Staff Engineer, Backend/Full-Stack Specialist.
* **Layout Structure:**
  1. **Header:** Name, target job title (matching JD), location, email, phone, LinkedIn, GitHub/Portfolio.
  2. **Executive Strategic Summary (3 lines):** Concise statement of total experience, architectural specializations, scale handled (e.g., millions of DAU, petabyte data lakes), and primary tech stack.
  3. **Grouped Core Technical Competencies:** Categorized table/pills (e.g., *Core Languages*, *Frameworks & Distributed Systems*, *Cloud & DevOps*, *Databases & Storage*).
  4. **Professional Experience with Multi-Role Progression:**
     * Company Name, Overall Tenure, and Location.
     * Nested sub-roles showing internal promotions and expanded scope of ownership.
     * Google X-Y-Z bullet points: Action verb + metric accomplishment + architectural rationale.
     * Technology Tag Chips per role (e.g., `[Go, Kafka, Kubernetes, PostgreSQL, gRPC]`).
  5. **Selected Key Projects / Architectural Impact:** Dedicated section for high-profile system designs, patents, or open-source libraries.
  6. **Education & Certifications:** Concise, compact placement at the footer.

### Template 2: `executive_architect` (Enterprise & Architecture Focus)
* **Target Roles:** Principal Engineer, Solutions Architect, Engineering Manager, VP of Engineering.
* **Layout Structure:**
  * Emphasizes **business impact alongside deep technical depth**:
    * Direct ROI ($ saved via cloud refactoring, revenue unlocked by new products).
    * Team leadership metrics (mentored X engineers, drove hiring, established engineering RFC culture).
    * System SLA/SLO metrics (achieved 99.99% uptime, reduced MTTR by 60%).
  * Clean, elegant typography with subtle section dividers.

### Template 3: `modern_senior` (High-Density Minimalist)
* **Target Roles:** Silicon Valley startups, high-growth scale-ups, and cutting-edge tech companies.
* **Layout Structure:**
  * Clean modern Grotesk typography (Inter / Roboto / Source Code Pro for code tags).
  * Highly optimized for visual scanning by human recruiters in **6 to 8 seconds**.
  * Dynamic vertical spacing calculation ensuring it fits precisely on 1 full page (or 2 full pages) with zero awkward tailing orphans.

---

## 3. PDF Compilation Engine: Typst vs. HTML/Weasyprint

### Why Typst is the Primary PDF Engine
1. **True Native Typography:** Typst generates vector-grade PDFs with sub-pixel text rendering and perfect kerning, outperforming HTML-to-PDF converters in print quality.
2. **Lightning Fast:** Typst compiles in **~15–30 milliseconds** (compared to 1.5–3.0 seconds for headless Chromium / Puppeteer or Weasyprint).
3. **100% ATS Selectable Text:** Outputs clean, compliant UTF-8 text streams with standard metadata headers that parse flawlessly in Workday, Greenhouse, Lever, and Taleo parsers.
4. **Precise Box Model & Page Constraint Logic:** Typst allows programmable layout constraints (`#box`, `#grid`, conditional spacing), guaranteeing that text scales and wraps predictably without page-overflow glitches.

### Fallback Engine: HTML + Tailwind + Weasyprint
For customized web preview rendering and environments where native Typst binaries cannot be deployed, an identical HTML/CSS renderer using **Weasyprint** or headless print-to-PDF is maintained in parallel.

---

## 4. ATS Optimization Rules Enforced in Templates

1. **Standard Section Headers:** Uses universally recognized headers (*Professional Experience*, *Education*, *Technical Skills*, *Summary*). Avoids creative headers like *"My Journey"* or *"Where I've Been"*.
2. **No Multi-Column Tables for Core Content:** Text is arranged in a linear logical flow so parsers don't read across column boundaries.
3. **Zero Icons as Text Substitutes:** Phone, email, and location are accompanied by plain text, not icon-only glyphs that confuse optical parsers.
4. **Standard Web-Safe Fonts:** Inter, Helvetica, Arial, Calibri, or Roboto with standard standard font encodings.
5. **Machine-Readable Dates:** Standardized formats (e.g., `Jan 2021 – Present` or `2021-01 – Present`).
