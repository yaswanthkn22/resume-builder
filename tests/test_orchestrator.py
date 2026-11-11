import pytest
from src.pipeline.orchestrator import ResumeOrchestrator
from src.models.profile import BaseProfile, WorkExperience, Education
from src.models.options import TailorOptions
from src.providers.mock_provider import MockLLMProvider
from src.agents.strategist import CareerStrategistAgent
from src.agents.architect import DocumentArchitectAgent
from src.agents.critic import QualityCriticAgent


@pytest.fixture
def sample_profile():
    return BaseProfile(
        fullName="Alex Morgan",
        email="alex.morgan@test.com",
        phone="+1-555-0100",
        currentLocation="San Francisco, CA",
        yearsOfExperience=7,
        professionalSummary="Senior Backend Engineer with 7 years experience in Go and Kafka.",
        workExperiences=[
            WorkExperience(
                company="Acme Cloud Inc",
                title="Lead Backend Engineer",
                startDate="2022-01-01",
                isCurrent=True,
                bullets=[
                    "Built event stream platform handling 50k events/sec with Kafka and Go",
                    "Reduced AWS Lambda cold starts by 45%"
                ],
                technologiesUsed=["Go", "Kafka", "PostgreSQL", "AWS"]
            )
        ],
        educations=[
            Education(
                institution="UC Berkeley",
                degree="B.S. Computer Science",
                startYear=2015,
                endYear=2019
            )
        ]
    )


@pytest.mark.asyncio
async def test_orchestrator_full_pipeline_success(sample_profile):
    mock_prov = MockLLMProvider()
    orchestrator = ResumeOrchestrator(
        strategist=CareerStrategistAgent(provider=mock_prov),
        architect=DocumentArchitectAgent(provider=mock_prov),
        critic=QualityCriticAgent(provider=mock_prov),
    )

    jd = "Seeking Senior Systems Engineer with Go and Kafka experience."
    options = TailorOptions(pass_threshold=85, max_retries=2)

    result = await orchestrator.run(
        base_profile=sample_profile,
        job_description=jd,
        options=options,
    )

    assert result.page_count >= 1
    assert result.iterations_required == 1
    assert result.audit_report.passed is True
    assert result.audit_report.overall_score >= 85
    assert len(result.pdf_bytes) > 0
    assert "#set page(" in result.typst_markup


@pytest.mark.asyncio
async def test_orchestrator_self_healing_recovery(sample_profile):
    # Mock provider will simulate a syntax failure on attempt 1 of architect and recover on attempt 2
    mock_prov = MockLLMProvider(simulate_first_failure=True)
    orchestrator = ResumeOrchestrator(
        strategist=CareerStrategistAgent(provider=mock_prov),
        architect=DocumentArchitectAgent(provider=mock_prov),
        critic=QualityCriticAgent(provider=mock_prov),
    )

    jd = "Seeking Senior Systems Engineer with Go and Kafka experience."
    options = TailorOptions(pass_threshold=85, max_retries=2)

    result = await orchestrator.run(
        base_profile=sample_profile,
        job_description=jd,
        options=options,
    )

    # Self-healing successfully recovered on attempt 2
    assert result.iterations_required == 2
    assert result.page_count >= 1
    assert result.audit_report.passed is True
    assert len(result.pdf_bytes) > 0


@pytest.mark.asyncio
async def test_orchestrator_multi_page_support(sample_profile):
    mock_prov = MockLLMProvider()
    orchestrator = ResumeOrchestrator(
        strategist=CareerStrategistAgent(provider=mock_prov),
        architect=DocumentArchitectAgent(provider=mock_prov),
        critic=QualityCriticAgent(provider=mock_prov),
    )

    jd = "Seeking Senior Lead Architect for extensive cross-functional projects."
    options = TailorOptions(page_target=2, pass_threshold=85, max_retries=2)

    result = await orchestrator.run(
        base_profile=sample_profile,
        job_description=jd,
        options=options,
    )

    assert result.page_count >= 1
    assert result.audit_report.passed is True
    assert result.audit_report.page_budget_pillar.status.value == "PASSED"
    assert len(result.pdf_bytes) > 0
