# Resume Builder Microservice — API Specification & Contract

**Version:** 1.1.0  
**Service:** `resume-builder`  
**Consuming Client:** `be-jobseeker` (Hono / Node.js backend) & Reverse Recruiting Services  
**Protocol:** REST / JSON + Multipart Form-Data  
**Base Path:** `/api/v1`  
**Authentication:** Header `X-Internal-API-Key: <SECRET>`  

---

## 1. Architecture & Service Topology

The `resume-builder` service is a high-performance Python microservice that ingests candidate profiles and target Job Descriptions (JDs), performs AI-driven career projection and bullet synthesis, and compiles ATS-optimized vector PDFs and Microsoft Word documents.

```mermaid
sequenceDiagram
    autonumber
    participant Client as be-jobseeker (Node.js)
    participant API as resume-builder (FastAPI)
    participant Extractor as LLM Extractor
    participant Writer as LLM Reference Writer
    participant Compiler as Typst & Docx Engine
    participant Critic as LLM Quality Critic

    Client->>API: POST /api/v1/tailor (or /tailor-upload)
    Note over API: Verifies X-Internal-API-Key
    
    alt Ingesting Raw Text or PDF
        API->>Extractor: Extract immutable candidate facts (ResumeFacts)
        Extractor-->>API: Facts (Name, Contact, Dates, Positions, Education)
    else Ingesting BaseProfile JSON
        API->>API: Map profile facts directly
    end

    loop Quality Optimization Loop (Up to max_retries + 1)
        API->>Writer: Synthesize TailoredContent (9 summary, 10 bullets/role)
        Writer-->>API: Validated TailoredContent JSON
        API->>Compiler: Render Typst (.typ) & Word (.docx)
        Compiler-->>API: Vector PDF Bytes (<25ms) + Docx Bytes
        API->>Critic: Audit resume content against JD (5-Pillar Rubric)
        Critic-->>API: QualityAuditResult (Score 0-100, Passed boolean, Feedback)
        alt Passed >= pass_threshold
            Note over API: Break retry loop immediately
        else Score < threshold AND attempts remain
            Note over API: Inject critic feedback into next iteration
        end
    end

    API-->>Client: 200 OK (pdf_base64, docx_base64, audit_report, metrics)
```

---

## 2. Authentication & Security

All `/api/v1/*` routes require internal pre-shared key authentication.

| Header Name | Type | Description |
| :--- | :--- | :--- |
| `X-Internal-API-Key` | String | Must match `INTERNAL_API_KEY` configured in the service environment. Checked via timing-safe `secrets.compare_digest`. |

### Error Responses
* **`401 Unauthorized`**: If header is missing or incorrect.
  ```json
  {
    "detail": "Invalid or missing X-Internal-API-Key header"
  }
  ```

*Exempt Routes:*
* `GET /health` (Public uptime and compiler health check)
* `GET /` (Static studio web UI)

---

## 3. Endpoints Specification

### 3.1. Tailor Resume (JSON Interface)

* **Route:** `POST /api/v1/tailor`
* **Content-Type:** `application/json`
* **Description:** Primary production interface. Ingests candidate profile (as structured JSON, raw text, or base64 PDF), synthesizes tailored bullets, renders vector PDF and optional Word document, and audits quality.

#### Request Headers
```http
Content-Type: application/json
X-Internal-API-Key: sample_secret_key_123
```

#### Request Schema (`TailorRequest`)

| Field | Type | Required | Description |
| :--- | :--- | :--- | :--- |
| `job_description` | `string` | **Yes** | Full target Job Description, required competencies, and tech stack. |
| `base_profile` | `BaseProfile` (Object) | Optional* | Structured candidate profile. (*At least one profile source is mandatory). |
| `base_resume_text` | `string` | Optional* | Plain text or markdown of the candidate's existing resume. |
| `base_resume_pdf_base64` | `string` | Optional* | Base64-encoded PDF binary of candidate's base resume. |
| `include_docx` | `boolean` | No (default: `false`) | If `true`, response includes `docx_base64` for Microsoft Word download. |
| `options` | `TailorOptions` (Object) | No | Execution, model, and threshold configurations. |

##### `options` Object Parameters

| Option | Type | Default | Description |
| :--- | :--- | :--- | :--- |
| `pass_threshold` | `integer` | `85` | Minimum score (0–100) required to pass the 5-pillar audit. |
| `max_retries` | `integer` | `2` | Max self-healing iterations if score is below threshold. |
| `strategist_provider` | `string` | `null` (env default) | LLM provider for extraction and writing: `DEEPSEEK`, `ANTHROPIC`, `OPENAI`, `GEMINI`, `MOCK`. |
| `critic_provider` | `string` | `null` (env default) | LLM provider for 5-pillar audit: `DEEPSEEK`, `ANTHROPIC`, `OPENAI`, `GEMINI`, `MOCK`. |
| `page_target` | `integer` | `null` | Accepted for backward compatibility. |
| `style_intent` | `object` | `null` | Accepted for backward compatibility. |

#### Request Example (JSON)
```json
{
  "base_profile": {
    "fullName": "Alex Morgan",
    "email": "alex.morgan@gmail.com",
    "phone": "+1-555-0199",
    "currentLocation": "San Francisco, CA",
    "yearsOfExperience": 7,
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
    "educations": [
      {
        "institution": "UC Berkeley",
        "degree": "B.S. Computer Science",
        "startYear": 2015,
        "endYear": 2019
      }
    ]
  },
  "job_description": "Seeking Senior Distributed Systems Engineer to scale event ledgers. Requirements: 5+ years with Go, Kafka, Kubernetes.",
  "include_docx": true,
  "options": {
    "pass_threshold": 85,
    "max_retries": 2,
    "strategist_provider": "DEEPSEEK"
  }
}
```

#### Response (`200 OK`)
```json
{
  "success": true,
  "data": {
    "overall_quality_score": 92,
    "passed": true,
    "page_count": 2,
    "iterations_required": 1,
    "evaluation_summary": "Quality score 92/100 after 1 iteration(s).",
    "audit_report": {
      "overall_score": 92,
      "passed": true,
      "ats_keyword_pillar": {
        "score": 24,
        "max_score": 25,
        "status": "PASSED",
        "feedback": "Core competencies Go, Kafka, Kubernetes well integrated.",
        "missing_elements": []
      },
      "metric_density_pillar": {
        "score": 23,
        "max_score": 25,
        "status": "PASSED",
        "feedback": "80% of bullets quantified using X-Y-Z formula.",
        "missing_elements": []
      },
      "human_tone_pillar": {
        "score": 19,
        "max_score": 20,
        "status": "PASSED",
        "feedback": "Direct technical prose, zero AI buzzwords.",
        "missing_elements": []
      },
      "plausibility_pillar": {
        "score": 18,
        "max_score": 20,
        "status": "PASSED",
        "feedback": "Grounding in candidate history verified.",
        "missing_elements": []
      },
      "page_budget_pillar": {
        "score": 8,
        "max_score": 10,
        "status": "PASSED",
        "feedback": "Balanced vertical density and margins.",
        "missing_elements": []
      },
      "critique_for_generator": null
    },
    "typst_markup": "#set page(paper: \"us-letter\", margin: (x: 28.8pt, top: 35.5pt, bottom: 39.6pt))...",
    "pdf_base64": "JVBERi0xLjcKJeLjz9MKMSAwIG9iago8PAovVHlwZSAvQ2F0YWxvZwov...",
    "docx_base64": "UEsDBBQABgAIAAAAIQDfpnXU4AEAAB4FAAATAAgCW0NvbnRlbnRfVHlw...",
    "pdf_byte_size": 28410,
    "compilation_time_ms": 16.4
  }
}
```

*(Note: `docx_base64` is excluded when `include_docx: false`).*

---

### 3.2. Tailor Resume via Multipart Upload

* **Route:** `POST /api/v1/tailor-upload`
* **Content-Type:** `multipart/form-data`
* **Description:** Ideal for web clients and direct file uploads. Ingests a raw candidate resume PDF directly as binary, parses text, and runs tailoring.

#### Form Parameters

| Field Name | Type | Required | Description |
| :--- | :--- | :--- | :--- |
| `resume_file` | Binary File | **Yes** | Base candidate resume PDF (must be <= 10 MB, text-based PDF). |
| `job_description` | String | **Yes** | Target Job Description. |
| `include_docx` | Boolean | No (default: `false`) | Set to `true` to receive base64 Word `.docx`. |
| `pass_threshold` | Integer | No (default: `85`) | Score required to pass quality check. |
| `max_retries` | Integer | No (default: `2`) | Retry ceiling. |
| `strategist_provider` | String | No | Model provider override (`DEEPSEEK`, `ANTHROPIC`, etc.). |
| `critic_provider` | String | No | Critic provider override. |

#### cURL Example
```bash
curl -X POST "http://localhost:8001/api/v1/tailor-upload" \
  -H "X-Internal-API-Key: sample_secret_key_123" \
  -F "resume_file=@/path/to/resume.pdf" \
  -F "job_description=Seeking Senior Distributed Systems Engineer..." \
  -F "include_docx=true"
```

#### Response
Returns identical schema as [`POST /api/v1/tailor`](#response-200-ok).

---

### 3.3. Direct Typst Compiler

* **Route:** `POST /api/v1/compile-typst`
* **Content-Type:** `application/json`
* **Description:** Compiles arbitrary Typst markup into a vector PDF without invoking any LLM providers (<25ms native execution).

#### Request Body
```json
{
  "typst_markup": "#set page(paper: \"us-letter\", margin: 2cm)\n#text(size: 14pt, weight: \"bold\")[Alex Morgan]"
}
```

#### Response (`200 OK`)
```json
{
  "success": true,
  "data": {
    "pdf_base64": "JVBERi0xLjcKJeLjz9MKMSAw...",
    "page_count": 1,
    "compilation_time_ms": 12.3,
    "warnings": []
  }
}
```

#### Error Response (`400 Bad Request`)
If Typst syntax is invalid:
```json
{
  "success": false,
  "error": "Typst compilation failed: error: unknown variable: undefined_var at line 2",
  "detail": {
    "line": 2,
    "column": 5,
    "message": "unknown variable: undefined_var"
  }
}
```

---

### 3.4. Standalone Document Inspector & Critic

* **Route:** `POST /api/v1/inspect`
* **Content-Type:** `application/json`
* **Description:** Audits an existing resume and Typst markup against a JD using the 5-Pillar Rubric.

#### Request Body
```json
{
  "typst_markup": "#set page(paper: \"us-letter\")...",
  "job_description": "Looking for Go and Kafka engineer...",
  "page_target": 1
}
```

#### Response (`200 OK`)
```json
{
  "success": true,
  "data": {
    "overall_score": 88,
    "passed": true,
    "ats_keyword_pillar": { "score": 22, "max_score": 25, "status": "PASSED", "feedback": "...", "missing_elements": [] },
    "metric_density_pillar": { "score": 21, "max_score": 25, "status": "PASSED", "feedback": "...", "missing_elements": [] },
    "human_tone_pillar": { "score": 19, "max_score": 20, "status": "PASSED", "feedback": "...", "missing_elements": [] },
    "plausibility_pillar": { "score": 18, "max_score": 20, "status": "PASSED", "feedback": "...", "missing_elements": [] },
    "page_budget_pillar": { "score": 8, "max_score": 10, "status": "PASSED", "feedback": "...", "missing_elements": [] },
    "critique_for_generator": null
  }
}
```

---

### 3.5. Model & Provider Discovery

* **Route:** `GET /api/v1/models`
* **Description:** Returns all registered LLM providers, supported roles, active default providers, and Typst compiler availability.

#### Response (`200 OK`)
```json
{
  "success": true,
  "available_providers": ["DEEPSEEK", "ANTHROPIC", "OPENAI", "GEMINI", "MOCK"],
  "roles": {
    "strategist": ["DEEPSEEK", "ANTHROPIC", "OPENAI", "GEMINI", "MOCK"],
    "architect": ["ANTHROPIC", "DEEPSEEK", "OPENAI", "GEMINI", "MOCK"],
    "critic": ["DEEPSEEK", "ANTHROPIC", "OPENAI", "GEMINI", "MOCK"]
  },
  "default_configuration": {
    "strategist": "DEEPSEEK",
    "architect": "GEMINI",
    "critic": "GEMINI"
  },
  "typst_compiler": {
    "available": true,
    "version": "0.15.2"
  }
}
```

---

### 3.6. Dynamic Prompts Configuration

Used for inspecting and hot-reloading prompt directives without restarting the service.

#### 3.6.1. Retrieve Prompts (`GET /api/v1/prompts`)
* **Response (`200 OK`):**
```json
{
  "success": true,
  "prompts": {
    "extractor": {
      "system_prompt": "Extract fixed candidate facts from the base resume..."
    },
    "reference_writer": {
      "system_prompt": "Write a tailored CV as a professional resume writer..."
    },
    "strategist": {
      "system_prompt": "You are an elite Executive Career Strategist..."
    },
    "architect": {
      "system_prompt": "You are a Master Document Architect..."
    },
    "critic": {
      "system_prompt": "You are an exacting Automated Quality Critic..."
    }
  }
}
```

#### 3.6.2. Update Prompts (`PUT /api/v1/prompts`)
* **Request Body:** Must match the `PromptsConfig` schema.
* **Validation:** Rejects arbitrary unstructured dicts with `422 Unprocessable Entity`.
* **Behavior:** Saves directly to `prompts.json` on disk; pipeline reloads the new directives on the next request.

---

### 3.7. Health Check (Unauthenticated)

* **Route:** `GET /health`
* **Authentication:** None
* **Description:** Used by AWS ALB, Lambda Web Adapter, or Kubernetes liveness probes.

#### Response (`200 OK`)
```json
{
  "status": "ok",
  "uptime_seconds": 342.15,
  "typst_compiler": {
    "available": true,
    "version": "0.15.2"
  }
}
```

---

## 4. HTTP Status Codes & Error Semantics

| Code | Status | Meaning | Typical Cause |
| :---: | :--- | :--- | :--- |
| `200` | OK | Success | Successful generation, compilation, or query. |
| `400` | Bad Request | Client Error | Malformed base64 encoding or invalid Typst syntax. |
| `401` | Unauthorized | Auth Error | Missing or incorrect `X-Internal-API-Key`. |
| `413` | Payload Too Large | Size Exceeded | Uploaded resume PDF exceeds 10 MB limit. |
| `422` | Unprocessable Entity | Validation Failed | Empty JD, PDF without readable text, or missing prompt fields. |
| `500` | Internal Server Error | Server Fault | Native Typst binary crash or unhandled runtime failure. |
| `502` | Bad Gateway | Upstream Failure | LLM provider failed to generate required bullet counts after all retries. |

---

## 5. Client Integration Guidelines for `be-jobseeker`

1. **Handling Binary Outputs**:
   - The API returns standard Base64 for `pdf_base64` and `docx_base64`.
   - In Node.js / Hono:
     ```typescript
     const pdfBuffer = Buffer.from(res.data.pdf_base64, 'base64');
     // Upload directly to Cloudflare R2 / AWS S3
     await s3.putObject({ Bucket: 'resumes', Key: 'alex-morgan.pdf', Body: pdfBuffer, ContentType: 'application/pdf' });
     ```
2. **Quality Audit Enforcements**:
   - Check `res.data.passed`. If `false`, inspect `res.data.audit_report` to present actionable feedback to the user.
3. **Word (.docx) Export**:
   - Pass `include_docx: true` only when the candidate explicitly requests an editable Word document to minimize network payload.
4. **Timeouts & Latency**:
   - Tailoring involves multi-stage LLM generation (Extraction + Writing + Audit) and typically takes **8 to 22 seconds** depending on provider response times.
   - Configure client HTTP timeout to **60 seconds**.
