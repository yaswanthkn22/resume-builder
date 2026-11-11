# ADR 04: API Contract & `be-jobseeker` Integration

**Status:** Approved  
**Integration:** Internal Microservice HTTP Interface  
**Protocol:** RESTful JSON + Binary PDF streams  

---

## 1. Overview & Service Relationship

The **Resume Builder Service** runs as a dedicated Python microservice designed to serve as an internal high-performance tool for `be-jobseeker`.

```
[be-jobseeker (Hono / Node.js)]
       │
       │ HTTP POST /api/v1/tailor
       │ Header: X-Internal-API-Key: secret_token
       ▼
[resume-builder (FastAPI / Python)]
       ├── 1. LLM Provider (DeepSeek-R1 / Claude 3.5 Sonnet)
       ├── 2. Automated Quality Checker (Critic Agent)
       └── 3. Deterministic PDF Compiler (Typst Engine)
       │
       ▼ Returns { tailored_json, quality_score, pdf_base64 }
[be-jobseeker]
       │
       ▼ Stores PDF to Cloudflare R2 & attaches to Application Task
```

---

## 2. API Endpoints

### 2.1 Full Tailoring & Compilation Pipeline
* **Endpoint:** `POST /api/v1/tailor`
* **Description:** Executes the full 3-phase pipeline: strategic generation, critic evaluation with auto-correction, and deterministic PDF compilation.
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
    "template": "senior_tech_lead",
    "page_target": 1,
    "pass_threshold": 80,
    "max_retries": 2,
    "preferred_provider": "DEEPSEEK"
  }
}
```

* **Response (`200 OK`):**
```json
{
  "success": true,
  "data": {
    "overall_quality_score": 92,
    "evaluation_summary": "Passed all 5 pillars with 88% ATS keyword coverage and 85% Google X-Y-Z metric density.",
    "iterations_required": 1,
    "tailored_resume_json": {
      "headline": "Senior Distributed Systems Engineer",
      "summary": "Distributed systems engineer with 7 years of experience architecting fault-tolerant event streaming backends. Proven track record scaling Go and Kafka microservices to 50k+ QPS with 99.99% uptime.",
      "technical_skills": {
        "Languages": ["Go (Golang)", "Python", "SQL", "Bash"],
        "Distributed Systems & Streaming": ["Apache Kafka", "gRPC", "RabbitMQ", "Event-Driven Architecture"],
        "Cloud & Infrastructure": ["Kubernetes (K8s)", "Docker", "AWS (EKS, Lambda, S3)", "Terraform"],
        "Databases & Storage": ["PostgreSQL", "Redis", "Elasticsearch"]
      },
      "experiences": [ ... ]
    },
    "pdf_base64": "JVBERi0xLjQKJcTl8uXr... [Valid PDF Binary Stream]",
    "pdf_byte_size": 42190
  }
}
```

---

### 2.2 Standalone Quality Inspection Endpoint
* **Endpoint:** `POST /api/v1/inspect`
* **Description:** Scores an existing resume JSON against a JD without regenerating or compiling PDF.
* **Request Body:**
```json
{
  "resume_json": { ... },
  "job_description": "We are seeking a Senior Distributed Systems Engineer..."
}
```
* **Response (`200 OK`):** Returns full `QualityAuditResult` with scores per pillar and actionable feedback.

---

### 2.3 Standalone PDF Compilation Endpoint
* **Endpoint:** `POST /api/v1/render`
* **Description:** Compiles verified resume JSON into PDF using a specified template (`senior_tech_lead`, `executive_architect`, `modern_senior`).
* **Response:** Returns `application/pdf` binary stream or JSON with base64.

---

### 2.4 Model Discovery Endpoint
* **Endpoint:** `GET /api/v1/models`
* **Description:** Lists all registered and configured frontier models, critic models, and templates.
* **Response (`200 OK`):**
```json
{
  "success": true,
  "available_providers": ["DEEPSEEK", "ANTHROPIC", "OPENAI", "GEMINI", "MOCK"],
  "available_templates": ["senior_tech_lead", "executive_architect", "modern_senior"],
  "default_generator": "deepseek-reasoner",
  "default_critic": "deepseek-chat"
}
```
