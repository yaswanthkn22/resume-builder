import pytest
from src.agents.strategist import CareerStrategistAgent
from src.agents.architect import DocumentArchitectAgent
from src.agents.critic import QualityCriticAgent
from src.models.profile import BaseProfile, WorkExperience, Education
from src.models.options import TailorOptions
from src.providers.mock_provider import MockLLMProvider


@pytest.fixture
def sample_profile():
    return BaseProfile(
        fullName="Alex Morgan",
        email="alex.morgan@test.com",
        phone="+1-555-0100",
        currentLocation="San Francisco, CA",
        yearsOfExperience=7,
        professionalSummary="Senior Backend Engineer with 7 years of experience building distributed systems in Go.",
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
async def test_strategist_agent(sample_profile):
    mock_prov = MockLLMProvider()
    strategist = CareerStrategistAgent(provider=mock_prov)
    jd = "Seeking Senior Systems Engineer with Go and Kafka experience."
    res = await strategist.generate_strategy(sample_profile, jd)
    assert "Acme Cloud Inc" in res
    assert "Senior Distributed Systems Engineer" in res


@pytest.mark.asyncio
async def test_architect_agent():
    mock_prov = MockLLMProvider()
    architect = DocumentArchitectAgent(provider=mock_prov)
    strategic_content = "Senior Distributed Systems Engineer at Acme Cloud"
    typst_code = await architect.generate_typst_markup(strategic_content)
    assert "#set page(" in typst_code
    assert "Alex Morgan" in typst_code


@pytest.mark.asyncio
async def test_critic_agent_multi_page_support():
    mock_prov = MockLLMProvider()
    critic = QualityCriticAgent(provider=mock_prov)
    typst_code = "#set page(paper: \"us-letter\")\nPage 1\n#pagebreak()\nPage 2"
    jd = "Senior Engineer"
    
    # Multi-page resume for senior engineer naturally passes
    audit = await critic.audit(
        resume_content="test",
        job_description=jd,
        typst_markup=typst_code,
        rendered_pages=2,
    )
    assert audit.page_budget_pillar.status.value == "PASSED"
    assert audit.page_budget_pillar.score == 10
    assert audit.passed is True
