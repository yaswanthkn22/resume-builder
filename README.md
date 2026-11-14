# Resume Builder Microservice (`resume-builder`)

High-performance internal AI service for the **Reverse Recruiting as a Service** platform (`be-jobseeker`).

Generates tailored resumes from a base resume and job description. The service uses FastAPI, Pydantic, a configurable model provider, and Typst for PDF rendering.

## Tailoring workflow

1. Extract and preserve candidate details from a PDF or text input, or use the supplied structured profile.
2. Generate and validate nine summary bullets, grouped technical skills, and ten distinct bullets per position.
3. Render the validated content with the fixed reference layout. The quality critic can send content feedback back to the writer.
4. Return the PDF, quality report, and Typst source. Generate an editable Word file from the same content when requested.

## 5. Multi-Provider Factory Architecture
Clean Strategy & Factory patterns decouple business logic from specific AI vendors:
* **DeepSeek:** `deepseek-reasoner` (R1) for JD reasoning, `deepseek-chat` (V3) for fast generation.
* **Anthropic:** `claude-3-7-sonnet` / `claude-3-5-sonnet` for natural human voice and Typst design.
* **OpenAI:** `gpt-4o`, `o3-mini` for structured generation.
* **Google:** `gemini-3.5-flash` through Vertex AI or the Gemini API.
* **Mock:** Deterministic mock provider for local unit testing without API costs.

---

## 📚 Architecture Decision Records (ADRs)

| Document | Title & Focus |
| :--- | :--- |
| [ADR 01](docs/01-architecture-and-llm-strategy.md) | **System Architecture & LLM Orchestration Strategy** (Multi-stage synthesis, fluid projection, multi-provider factory) |
| [ADR 02](docs/02-senior-career-templates-and-pdf-engine.md) | **Fluid Delegated Typst Document Synthesis & Self-Healing Engine** (Why static templates fail for 5–7 YOE, Typst advantages, self-healing loop) |
| [ADR 03](docs/03-quality-checker-and-scoring-rubric.md) | **Automated Quality Checker, Document Inspector & Self-Correction Feedback Loop** (5-pillar rubric, compiler diagnostics, closed loop) |
| [ADR 04](docs/04-api-and-be-jobseeker-integration.md) | **API Contract & `be-jobseeker` Integration** (REST endpoints, Typst compilation payloads, internal service auth) |

---

## 🛠️ API Quick Reference

| Method | Endpoint | Description |
| :--- | :--- | :--- |
| `POST` | `/api/v1/tailor` | **Full Pipeline:** Strategic generation + Fluid Typst design + Compiler + Quality audit |
| `POST` | `/api/v1/compile-typst` | **Direct Compiler:** Compiles raw Typst markup directly to PDF in < 25ms |
| `POST` | `/api/v1/inspect` | **Standalone Critic:** Scores any resume/Typst code against a JD with 5-pillar breakdown |
| `GET` | `/api/v1/models` | **Discovery:** Lists registered LLM providers, supported model roles, and compiler health |
| `GET` | `/health` | **Health Check:** Returns service uptime and compiler status |

---

## ⚡ Quickstart

### 1. Requirements
* Python 3.11+
* Typst CLI (`typst` on PATH or via python `typst` package)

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

DEFAULT_STRATEGIST_PROVIDER=DEEPSEEK
DEFAULT_ARCHITECT_PROVIDER=ANTHROPIC
DEFAULT_CRITIC_PROVIDER=DEEPSEEK
```

### 4. Run Development Server
```bash
uvicorn main:app --reload --port 8001
```
Open [`http://localhost:8001/docs`](http://localhost:8001/docs) to access the interactive Swagger documentation.

### Gemini with Google Cloud

Set these values in `.env`:

```env
GOOGLE_CLOUD_PROJECT=project-c273364f-1955-4961-95a
GOOGLE_CLOUD_LOCATION=global
GEMINI_MODEL=gemini-3.5-flash
```

When `GOOGLE_CLOUD_PROJECT` is set, Gemini uses Vertex AI with Application
Default Credentials. For local development, run
`gcloud auth application-default login`. On Google Cloud, use the workload's
service account with permission to invoke Vertex AI and enable the Vertex AI
API in the project. No Gemini API key is needed for this path.

Select `GEMINI` for the desired `DEFAULT_*_PROVIDER` stages or request provider.
Gemini requests omit the output token limit and use the model's default.
To use a Gemini API key instead, leave `GOOGLE_CLOUD_PROJECT` empty and set
`GEMINI_API_KEY`.

## Reference-format PDF and optional Word

Both tailoring endpoints use the fixed Letter, Times New Roman layout. The
workflow preserves the candidate details separately from the nine summary
bullets, grouped technical skills, and ten bullets per position. Page breaks
follow the generated content. The older page and styling inputs are accepted
for compatibility but do not override the reference layout.

Send a text-based PDF and the job description as multipart data:

```powershell
curl.exe --fail-with-body http://localhost:8001/api/v1/tailor-upload `
  -H "X-Internal-API-Key: $env:INTERNAL_API_KEY" `
  -F 'resume_file=@resume.pdf;type=application/pdf' `
  -F 'job_description=<job-description.txt' `
  -F 'strategist_provider=OPENAI' `
  -F 'include_docx=true' `
  -o result.json
```

The existing JSON response contains `data.pdf_base64` on success. When
`include_docx=true`, it also includes `data.docx_base64`. For the JSON
`/api/v1/tailor` endpoint, pass `include_docx` at the top level. Omit it for
PDF only. An unreadable PDF or a failed render returns an HTTP error.

```powershell
$result = Get-Content -Raw result.json | ConvertFrom-Json
[IO.File]::WriteAllBytes((Join-Path $PWD 'tailored.pdf'), [Convert]::FromBase64String($result.data.pdf_base64))
if ($result.data.docx_base64) {
  [IO.File]::WriteAllBytes((Join-Path $PWD 'tailored.docx'), [Convert]::FromBase64String($result.data.docx_base64))
}
```

Set `OPENAI_API_KEY` in this project's `.env` for live OpenAI generation.
The default provider is MOCK. The host needs Times New Roman available to
Typst. Word output also needs `times.ttf` and `timesbd.ttf`; on Windows these
default to the system Fonts directory. Set `CV_FONT_DIR` if installed elsewhere.


---

## 🚀 AWS Lambda Deployment

The service is fully automated for deployment as a containerized microservice to **AWS Lambda** with an HTTPS **Function URL** and native Typst compiler.

### 1. Configure Credentials in `.env`
Add your AWS IAM credentials to `.env`:

```ini
AWS_ACCESS_KEY_ID=your_access_key_here
AWS_SECRET_ACCESS_KEY=your_secret_key_here
AWS_REGION=ap-southeast-2
```

### 2. Run the Automated Deployment
You can deploy directly using PowerShell or Python:

```powershell
# Using PowerShell
.\deploy.ps1

# Or directly with Python
python deploy.py
```

### What the Script Automates:
1. Validates AWS caller identity and IAM permissions.
2. Automatically packages source code into a clean Unix-compliant ZIP archive.
3. Ensures Amazon ECR repository and S3 build bucket exist in the designated region.
4. Triggers AWS CodeBuild to compile the Docker container and push to ECR (no local Docker required).
5. Creates or updates the AWS Lambda function (`resume-builder-service`) with 1536 MB RAM, 90s timeout, and environment variables.
6. Configures public HTTPS Function URL with CORS.
7. Automatically attaches required resource policies (`lambda:InvokeFunctionUrl` and `lambda:InvokeFunction` with `InvokedViaFunctionUrl` condition).
8. Runs a live verification test (`GET /health`) and outputs the live endpoint.
