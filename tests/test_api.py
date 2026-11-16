import base64
import io
import pytest
from httpx import ASGITransport, AsyncClient
from src.main import app
from src.config import settings

AUTH_HEADER = {"X-Internal-API-Key": settings.INTERNAL_API_KEY}


@pytest.mark.asyncio
async def test_health_endpoint():
    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as ac:
        response = await ac.get("/health")
        assert response.status_code == 200
        data = response.json()
        assert data["status"] == "ok"
        assert data["typst_compiler"]["available"] is True
        assert "uptime_seconds" in data


@pytest.mark.asyncio
async def test_ui_index_served():
    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as ac:
        response = await ac.get("/")
        assert response.status_code == 200
        assert "Resume Builder Studio" in response.text


@pytest.mark.asyncio
async def test_auth_rejection_missing_header():
    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as ac:
        response = await ac.get("/api/v1/models")
        assert response.status_code == 401
        assert "Invalid or missing" in response.json()["detail"]


@pytest.mark.asyncio
async def test_auth_rejection_wrong_header():
    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as ac:
        response = await ac.get("/api/v1/models", headers={"X-Internal-API-Key": "wrong_key"})
        assert response.status_code == 401


@pytest.mark.asyncio
async def test_models_discovery_endpoint():
    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as ac:
        response = await ac.get("/api/v1/models", headers=AUTH_HEADER)
        assert response.status_code == 200
        data = response.json()
        assert data["success"] is True
        assert "DEEPSEEK" in data["available_providers"]
        assert "MOCK" in data["available_providers"]
        assert "strategist" in data["roles"]
        assert data["typst_compiler"]["available"] is True


@pytest.mark.asyncio
async def test_prompts_get_and_update():
    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as ac:
        # 1. Get prompts
        get_res = await ac.get("/api/v1/prompts", headers=AUTH_HEADER)
        assert get_res.status_code == 200
        data = get_res.json()
        assert data["success"] is True
        assert "strategist" in data["prompts"]

        # 2. Update prompts
        current = data["prompts"]
        original_sys = current["strategist"]["system_prompt"]
        current["strategist"]["system_prompt"] = original_sys + "\n# TEST UPDATE"

        put_res = await ac.put("/api/v1/prompts", json={"prompts": current}, headers=AUTH_HEADER)
        assert put_res.status_code == 200
        put_data = put_res.json()
        assert "# TEST UPDATE" in put_data["prompts"]["strategist"]["system_prompt"]

        # Restore original prompt
        current["strategist"]["system_prompt"] = original_sys
        await ac.put("/api/v1/prompts", json={"prompts": current}, headers=AUTH_HEADER)


@pytest.mark.asyncio
async def test_prompts_rejects_unstructured_dict():
    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as ac:
        # Pass arbitrary unstructured dict without strategist/architect/critic
        bad_payload = {"prompts": {"random_key": "some value", "foo": 123}}
        put_res = await ac.put("/api/v1/prompts", json=bad_payload, headers=AUTH_HEADER)
        # Must be rejected by Pydantic schema validation
        assert put_res.status_code == 422
        errors = put_res.json()["detail"]
        assert any("strategist" in str(err) for err in errors)


@pytest.mark.asyncio
async def test_compile_typst_endpoint():
    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as ac:
        payload = {
            "typst_markup": '#set page(paper: "us-letter", margin: 1.5cm)\n#text(size: 14pt, weight: "bold")[Test User]'
        }
        response = await ac.post("/api/v1/compile-typst", json=payload, headers=AUTH_HEADER)
        assert response.status_code == 200
        data = response.json()
        assert data["success"] is True
        assert data["data"]["page_count"] == 1
        assert len(data["data"]["pdf_base64"]) > 0
        pdf_bytes = base64.b64decode(data["data"]["pdf_base64"])
        assert pdf_bytes.startswith(b"%PDF")


@pytest.mark.asyncio
async def test_compile_typst_invalid_syntax():
    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as ac:
        payload = {"typst_markup": "#bad_function_name()"}
        response = await ac.post("/api/v1/compile-typst", json=payload, headers=AUTH_HEADER)
        assert response.status_code == 400
        assert "Typst compilation failed" in response.json()["detail"]


@pytest.mark.asyncio
async def test_inspect_endpoint():
    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as ac:
        payload = {
            "typst_markup": '#set page(paper: "us-letter")\nAlex Morgan - Senior Backend Engineer',
            "job_description": "We need a Senior Distributed Systems Engineer with Go and Kafka.",
            "page_target": 1
        }
        response = await ac.post("/api/v1/inspect", json=payload, headers=AUTH_HEADER)
        assert response.status_code == 200
        data = response.json()
        assert data["success"] is True
        assert "ats_keyword_pillar" in data["data"]
        assert "metric_density_pillar" in data["data"]


@pytest.mark.asyncio
async def test_full_tailor_pipeline_json():
    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as ac:
        payload = {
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
                        "endDate": None,
                        "isCurrent": True,
                        "bullets": [
                            "Built event stream platform handling 50k events/sec with Kafka and Go",
                            "Reduced AWS Lambda cold starts by 45%"
                        ],
                        "technologiesUsed": ["Go", "Kafka", "PostgreSQL", "AWS"]
                    }
                ],
                "skills": [
                    {"name": "Go", "category": "Languages"},
                    {"name": "Kafka", "category": "Distributed Systems"}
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
            "job_description": "We are seeking a Senior Distributed Systems Engineer to scale our core event ledger. Must have 5+ years with Go, Kafka, Kubernetes.",
            "options": {
                "page_target": 1,
                "style_intent": {
                    "density": "compact",
                    "visual_tone": "modern_technical",
                    "accent_color": "#0f172a"
                },
                "pass_threshold": 85,
                "max_retries": 2
            }
        }

        response = await ac.post("/api/v1/tailor", json=payload, headers=AUTH_HEADER)
        assert response.status_code == 200
        data = response.json()
        assert data["success"] is True
        res_data = data["data"]
        assert res_data["overall_quality_score"] >= 85
        assert res_data["passed"] is True
        assert res_data["page_count"] == 1
        assert len(res_data["pdf_base64"]) > 0
        assert "docx_base64" not in res_data


@pytest.mark.asyncio
async def test_full_tailor_pipeline_raw_text():
    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as ac:
        payload = {
            "base_resume_text": "Alex Morgan\nSenior Distributed Systems Engineer\n7 years experience with Go and Kafka at Acme Cloud Inc.",
            "job_description": "We are seeking a Senior Distributed Systems Engineer to scale our core event ledger.",
            "options": {
                "page_target": None  # Auto-decide
            }
        }

        response = await ac.post("/api/v1/tailor", json=payload, headers=AUTH_HEADER)
        assert response.status_code == 200
        data = response.json()
        assert data["success"] is True
        assert data["data"]["passed"] is True
        assert data["data"]["page_count"] in (1, 2)


@pytest.mark.asyncio
async def test_tailor_upload_multipart():
    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as ac:
        from src.compiler.typst_compiler import TypstCompiler
        fixture = await TypstCompiler().compile("Alex Morgan\n\nEngineer at Example Company")
        assert fixture.success
        pdf_bytes = fixture.pdf_bytes

        files = {"resume_file": ("my_resume.pdf", io.BytesIO(pdf_bytes), "application/pdf")}
        data = {
            "job_description": "Seeking Senior Systems Engineer with Go and Kafka experience.",
            "pass_threshold": "85",
            "max_retries": "2",
            "include_docx": "true",
        }

        response = await ac.post(
            "/api/v1/tailor-upload",
            data=data,
            files=files,
            headers={"X-Internal-API-Key": settings.INTERNAL_API_KEY},
        )
        assert response.status_code == 200
        res_json = response.json()
        assert res_json["success"] is True
        assert res_json["data"]["passed"] is True
        assert len(res_json["data"]["pdf_base64"]) > 0
        from docx import Document
        word = Document(io.BytesIO(base64.b64decode(res_json["data"]["docx_base64"])))
        assert any("Alex Morgan" in paragraph.text for paragraph in word.paragraphs)


@pytest.mark.asyncio
async def test_tailor_empty_work_experiences_falls_back_to_pdf_or_text():
    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as ac:
        from src.compiler.typst_compiler import TypstCompiler
        fixture = await TypstCompiler().compile("Madhu Patnam\n\nQA Automation Engineer at Acme")
        assert fixture.success

        payload = {
            "base_profile": {
                "fullName": "Madhu Patnam",
                "email": "madhu@example.com",
                "workExperiences": [],
            },
            "base_resume_pdf_base64": base64.b64encode(fixture.pdf_bytes).decode("ascii"),
            "job_description": "Seeking QA Automation Engineer with Playwright and Selenium experience.",
        }

        response = await ac.post("/api/v1/tailor", json=payload, headers=AUTH_HEADER)
        assert response.status_code == 200
        res_json = response.json()
        assert res_json["success"] is True
        assert len(res_json["data"]["pdf_base64"]) > 0

