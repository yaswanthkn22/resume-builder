# ADR 04: API Contract & `be-jobseeker` Integration

**Status:** Approved  
**Integration:** Internal Microservice HTTP Interface  
**Protocol:** RESTful JSON + Binary PDF streams  

---

## 1. Overview & Service Relationship

The **Resume Builder Service** runs as a dedicated Python microservice designed to serve as an internal high-performance engine for `be-jobseeker`.

```
[be-jobseeker (Hono / Node.js)]
       │
       │ HTTP POST /api/v1/tailor
       │ Header: X-Internal-API-Key: secret_token
       ▼
[resume-builder (FastAPI / Python)]
       ├── 1. Career Strategist LLM (DeepSeek-R1 / Claude 3.7 Sonnet)
       ├── 2. Document Architect LLM (Claude 3.5 Sonnet / DeepSeek-V3)
       ├── 3. Typst Native Compiler Engine (< 25ms vector build)
       └── 4. Automated Quality Critic & Compiler Inspector
       │
       ▼ Returns { typst_markup, pdf_base64, quality_score, page_count }
[be-jobseeker]
       │
       ▼ Stores PDF to Cloudflare R2 & attaches to Application Task
```

---

## 2. API Endpoints

### 2.1 Full Fluid Tailoring & Compilation Pipeline
* **Endpoint:** `POST /api/v1/tailor`
* **Description:** Executes the full 4-stage fluid synthesis: strategic content generation, fluid Typst document architecture, native compiler execution, and closed-loop quality/layout inspection.
* **Headers:**
  ```http
  Content-Type: application/json
  X-Internal-API-Key: <INTERNAL_SERVICE_KEY>
  ```
* **Request Body:**
```json
{
  "base_profile": {
    "fullName": "Alex Morgan",
    "phone": "+1-555-0199",
    "email": "alex.morgan.jobs@gmail.com",
    "currentLocation": "San Francisco, CA",
    "yearsOfExperience": 7,
    "professionalSummary": "Senior Backend Engineer with 7 years of experience building distributed systems in Go, Python, and AWS.",
    "targetTitles": ["Senior Backend Engineer", "Staff Engineer"],
    "workExperiences": [
      {
        "company": "Acme Cloud Inc",
        "title": "Lead Backend Engineer",
        "startDate": "2022-01-01",
        "endDate": null,
        "isCurrent": true,
        "bullets": [
          "Built event stream platform handling 50k events/sec with Kafka and Go",
          "Reduced AWS Lambda cold starts by 45%"
        ],
        "technologiesUsed": ["Go", "Kafka", "PostgreSQL", "AWS"]
      }
    ],
    "skills": [
      { "name": "Go", "category": "Languages" },
      { "name": "Kafka", "category": "Distributed Systems" }
    ],
    "educations": [
      {
        "institution": "UC Berkeley",
        "degree": "B.S. Computer Science",
        "fieldOfStudy": "Computer Science",
        "startYear": 2015,
        "endYear": 2019
      }
    ]
  },
  "job_description": "We are seeking a Senior Distributed Systems Engineer to scale our core event ledger. Must have 5+ years with Go, Kafka, Kubernetes, and high-throughput databases. Experience with zero-downtime migrations required.",
  "options": {
    "page_target": 1,
    "style_intent": {
      "density": "compact",
      "visual_tone": "modern_technical",
      "accent_color": "#0f172a"
    },
    "pass_threshold": 85,
    "max_retries": 2,
    "strategist_provider": "DEEPSEEK",
    "architect_provider": "ANTHROPIC",
    "critic_provider": "DEEPSEEK"
  }
}
```

* **Response (`200 OK`):**
```json
{
  "success": true,
  "data": {
    "overall_quality_score": 93,
    "passed": true,
    "page_count": 1,
    "iterations_required": 1,
    "evaluation_summary": "Passed all 5 pillars with 91% ATS keyword coverage, 86% Google X-Y-Z metric density, and strict 1-page budget adherence.",
    "audit_report": {
      "ats_keyword_pillar": { "score": 24, "status": "PASSED", "feedback": "Strong coverage of Go, Kafka, K8s, and event-driven patterns." },
      "metric_density_pillar": { "score": 23, "status": "PASSED", "feedback": "86% of bullets have measured quantitative metrics." },
      "human_tone_pillar": { "score": 19, "status": "PASSED", "feedback": "Natural technical authority, zero robotic clichés." },
      "plausibility_pillar": { "score": 19, "status": "PASSED", "feedback": "Grounded in historical tenure and plausible tech extensions." },
      "page_budget_pillar": { "score": 10, "status": "PASSED", "feedback": "Perfect 1-page vertical fill without overflow." }
    },
    "typst_markup": "#set page(paper: \"us-letter\", margin: (x: 1.5cm, y: 1.4cm))\n#set text(font: (\"Inter\", \"Helvetica\"), size: 9.8pt)...\n",
    "pdf_base64": "JVBERi0xLjQKJcTl8uXr... [Valid Vector PDF Binary Stream]",
    "pdf_byte_size": 39820,
    "compilation_time_ms": 21.4
  }
}
```

---

### 2.2 Direct Typst Compilation Endpoint
* **Endpoint:** `POST /api/v1/compile-typst`
* **Description:** Compiles raw Typst markup directly to PDF without invoking LLMs (useful for quick previews, agent manual edits, or re-renders).
* **Request Body:**
```json
{
  "typst_markup": "#set page(paper: \"us-letter\")...\n#text(size: 14pt, weight: \"bold\")[Alex Morgan]"
}
```
* **Response (`200 OK`):**
```json
{
  "success": true,
  "data": {
    "page_count": 1,
    "compilation_time_ms": 18.2,
    "pdf_base64": "JVBERi0xLjQKJcTl8uXr...",
    "pdf_byte_size": 38410
  }
}
```

---

### 2.3 Standalone Quality Inspection Endpoint
* **Endpoint:** `POST /api/v1/inspect`
* **Description:** Scores existing resume content or Typst code against a JD without regenerating.
* **Request Body:**
```json
{
  "typst_markup": "...",
  "job_description": "We are seeking a Senior Distributed Systems Engineer...",
  "page_target": 1
}
```
* **Response (`200 OK`):** Returns full `QualityAuditResult` with scores per pillar and actionable critique.

---

### 2.4 Model Discovery Endpoint
* **Endpoint:** `GET /api/v1/models`
* **Description:** Lists all registered and configured LLM providers, supported roles, and compiler availability.
* **Response (`200 OK`):**
```json
{
  "success": true,
  "available_providers": ["DEEPSEEK", "ANTHROPIC", "OPENAI", "GEMINI", "MOCK"],
  "roles": {
    "strategist": ["deepseek-reasoner", "claude-3-7-sonnet", "gpt-4o", "o3-mini"],
    "architect": ["claude-3-5-sonnet", "deepseek-chat", "gpt-4o"],
    "critic": ["deepseek-chat", "claude-3-5-haiku", "gpt-4o-mini"]
  },
  "default_configuration": {
    "strategist": "DEEPSEEK (deepseek-reasoner)",
    "architect": "ANTHROPIC (claude-3-5-sonnet)",
    "critic": "DEEPSEEK (deepseek-chat)"
  },
  "typst_compiler": {
    "available": true,
    "version": "0.11.0+"
  }
}
```