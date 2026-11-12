"""Deterministic Mock LLM Provider for local development, CI/CD, and offline testing."""

import json
from typing import Dict, List, Optional
from src.providers.base import ILLMProvider
from src.providers.rate_limiter import ProviderRateLimiter


class MockLLMProvider(ILLMProvider):
    """Provides deterministic responses for Strategist, Architect, and Critic stages."""

    def __init__(
        self,
        simulate_first_failure: bool = False,
        rate_limiter: Optional[ProviderRateLimiter] = None,
    ):
        super().__init__(rate_limiter=rate_limiter or ProviderRateLimiter(max_rpm=100000, max_concurrency=1000))
        self.simulate_first_failure = simulate_first_failure
        self.call_count = 0
        self.architect_call_count = 0

    @property
    def provider_name(self) -> str:
        return "MOCK"

    async def _generate_impl(
        self,
        messages: List[Dict[str, str]],
        system_prompt: Optional[str] = None,
        model: Optional[str] = None,
        temperature: float = 0.7,
        max_tokens: int = 4096,
    ) -> str:
        self.call_count += 1
        combined_text = " ".join([m.get("content", "") for m in messages])
        sys_text = system_prompt or ""
        sys_lower = sys_text.lower()
        combined_lower = f"{sys_lower} {combined_text.lower()}"

        if '"title": "ResumeFacts"' in sys_text:
            source = json.loads(messages[-1]["content"])["resume"]
            lines = [line.strip() for line in source.splitlines() if line.strip()]
            return json.dumps({
                "name": lines[0],
                "headline": "",
                "contact": "",
                "education": [],
                "positions": [{
                    "title": "Software Engineer", "employer": "Example Company",
                    "location": "", "dates": "",
                }],
            })
        if '"title": "TailoredContent"' in sys_text:
            payload = json.loads(messages[-1]["content"])
            return json.dumps({
                "summary": [f"Improved service reliability for workflow {n}." for n in range(1, 10)],
                "skills": [{"category": "Engineering", "skills": "APIs, SQL, Testing"}],
                "experience": [[
                    f"Updated validation for workflow {n} to return actionable errors."
                    for n in range(1, 11)
                ] for _ in payload["positions_in_order"]],
            })

        # 1. Check for Critic explicitly
        if "quality critic" in sys_lower or "5-pillar" in sys_lower or "audit this resume" in combined_lower:
            return self._mock_critic_response(combined_lower)

        # 2. Check for Strategist explicitly
        if "career strategist" in sys_lower or "candidate fluid profile" in combined_lower or "target job description" in combined_lower:
            return self._mock_strategist_response(combined_text)

        # 3. Check for Architect / Typst explicitly
        if "document architect" in sys_lower or "typst markup" in combined_lower or "#set page" in combined_lower or "typst" in sys_lower:
            return self._mock_architect_response(combined_text)

        # Default fallback to strategist
        return self._mock_strategist_response(combined_text)

    def _mock_strategist_response(self, text: str) -> str:
        return json.dumps({
            "target_role": "Senior Distributed Systems Engineer",
            "candidate_projection": "Staff / Senior Systems Architect with deep Go, Kafka, and distributed ledger expertise.",
            "styling_intent": {
                "density": "compact",
                "visual_tone": "modern_technical",
                "accent_color": "#0f172a"
            },
            "summary": "Senior Systems Engineer with 7+ years architecting high-throughput event processing pipelines and distributed ledger services. Expert in Go, Kafka, and Kubernetes with proven track record scaling architectures to 50k+ events/sec.",
            "core_skills": [
                {"category": "Languages", "skills": ["Go (Golang)", "Python", "SQL", "Rust"]},
                {"category": "Distributed Systems", "skills": ["Apache Kafka", "Kubernetes", "gRPC", "Docker", "RabbitMQ"]},
                {"category": "Cloud & Data", "skills": ["AWS (ECS, Lambda, RDS)", "PostgreSQL", "Redis", "Terraform"]}
            ],
            "tailored_experiences": [
                {
                    "company": "Acme Cloud Inc",
                    "title": "Lead Backend Engineer",
                    "dates": "Jan 2022 - Present",
                    "location": "San Francisco, CA",
                    "bullets": [
                        "Architected distributed event ledger processing 50k+ events/sec utilizing Go and Kafka, improving transaction throughput by 68%.",
                        "Engineered zero-downtime database migration for 12TB PostgreSQL cluster with zero SLA breaches across 4.2M active accounts.",
                        "Optimized AWS Lambda cold-start overhead by 45% through custom Go runtime compilation and connection pooling.",
                        "Mentored team of 6 engineers on event-driven microservices architecture, reducing release cycle time from 14 days to 4 hours."
                    ]
                }
            ],
            "educations": [
                {
                    "institution": "UC Berkeley",
                    "degree": "B.S. in Computer Science",
                    "year": "2015 - 2019"
                }
            ]
        }, indent=2)

    def _mock_architect_response(self, text: str) -> str:
        self.architect_call_count += 1

        # Check if we should simulate error on first try of architect
        if self.simulate_first_failure and self.architect_call_count == 1:
            return "#invalid_typst_syntax_for_test()"

        # Check if page target is 2 pages
        target_2_pages = "page_target: 2" in text.lower() or "target pages: 2" in text.lower() or "strictly 2" in text.lower()

        if target_2_pages:
            return """#set page(
  paper: "us-letter",
  margin: (x: 1.5cm, top: 1.4cm, bottom: 1.4cm)
)
#set text(
  font: ("Inter", "Helvetica", "Arial"),
  size: 9.8pt,
  fill: rgb("#111827")
)
#set par(justify: true, leading: 0.55em)

#let section_heading(title) = {
  v(8pt)
  text(size: 11pt, weight: "bold", fill: rgb("#0f172a"), upper(title))
  v(-3pt)
  line(length: 100%, stroke: 0.75pt + rgb("#cbd5e1"))
  v(4pt)
}

#let exp_item(company, location, role_title, dates, bullets) = {
  grid(
    columns: (1fr, auto),
    text(weight: "bold", size: 10pt, company),
    text(style: "italic", fill: rgb("#475569"), location)
  )
  grid(
    columns: (1fr, auto),
    text(weight: "medium", style: "italic", fill: rgb("#1e293b"), role_title),
    text(style: "italic", fill: rgb("#64748b"), dates)
  )
  v(2pt)
  for b in bullets [
    - #b
  ]
  v(4pt)
}

// Header
#align(center)[
  #text(size: 18pt, weight: "bold", fill: rgb("#0f172a"))[Alex Morgan] \\
  #v(2pt)
  #text(size: 9.2pt, fill: rgb("#475569"))[
    San Francisco, CA | +1-555-0199 | alex.morgan.jobs\\@gmail.com | linkedin.com/in/alexmorgan
  ]
]

#section_heading("Professional Summary")
Senior Systems Engineer with 7+ years of experience architecting high-throughput event processing pipelines and distributed ledger services. Expert in Go, Kafka, and Kubernetes with proven track record scaling architectures to 50k+ events/sec.

#section_heading("Core Competencies & Technical Skills")
- *Languages:* Go (Golang), Python, SQL, Rust, C++
- *Distributed Systems:* Apache Kafka, Kubernetes, gRPC, Docker, RabbitMQ, Envoy
- *Cloud & Data Platforms:* AWS (ECS, Lambda, RDS), PostgreSQL, Redis, Terraform

#section_heading("Professional Experience")
#exp_item(
  "Acme Cloud Inc",
  "San Francisco, CA",
  "Lead Backend Engineer",
  "Jan 2022 - Present",
  (
    "Architected distributed event ledger processing 50k+ events/sec utilizing Go and Kafka, improving transaction throughput by 68%.",
    "Engineered zero-downtime database migration for 12TB PostgreSQL cluster with zero SLA breaches across 4.2M active accounts.",
    "Optimized AWS Lambda cold-start overhead by 45% through custom Go runtime compilation and connection pooling.",
    "Mentored team of 6 engineers on event-driven microservices architecture, reducing release cycle time from 14 days to 4 hours."
  )
)

#pagebreak()

#section_heading("Extended Technical Projects & Systems")
#exp_item(
  "Open Source Ledger Framework",
  "Global Distributed",
  "Core Maintainer & Author",
  "2021 - Present",
  (
    "Authored high-performance distributed raft consensus library with over 2.4k GitHub stars and 150k monthly downloads.",
    "Benchmarked p99 consensus latency under 4ms across cross-region clusters with zero packet loss."
  )
)

#section_heading("Education")
#grid(
  columns: (1fr, auto),
  text(weight: "bold")[UC Berkeley],
  text(style: "italic")[Berkeley, CA]
)
#grid(
  columns: (1fr, auto),
  text(style: "italic")[B.S. in Computer Science],
  text(style: "italic")[2015 - 2019]
)
"""

        # 1-page compact layout
        return """#set page(
  paper: "us-letter",
  margin: (x: 1.5cm, top: 1.3cm, bottom: 1.3cm)
)
#set text(
  font: ("Inter", "Helvetica", "Arial"),
  size: 9.5pt,
  fill: rgb("#111827")
)
#set par(justify: true, leading: 0.52em)

#let section_heading(title) = {
  v(6pt)
  text(size: 10.5pt, weight: "bold", fill: rgb("#0f172a"), upper(title))
  v(-3pt)
  line(length: 100%, stroke: 0.75pt + rgb("#cbd5e1"))
  v(3pt)
}

#let exp_item(company, location, role_title, dates, bullets) = {
  grid(
    columns: (1fr, auto),
    text(weight: "bold", size: 9.8pt, company),
    text(style: "italic", fill: rgb("#475569"), location)
  )
  grid(
    columns: (1fr, auto),
    text(weight: "medium", style: "italic", fill: rgb("#1e293b"), role_title),
    text(style: "italic", fill: rgb("#64748b"), dates)
  )
  v(1pt)
  for b in bullets [
    - #b
  ]
  v(3pt)
}

// Header
#align(center)[
  #text(size: 16pt, weight: "bold", fill: rgb("#0f172a"))[Alex Morgan] \\
  #v(2pt)
  #text(size: 9pt, fill: rgb("#475569"))[
    San Francisco, CA | +1-555-0199 | alex.morgan.jobs\\@gmail.com | linkedin.com/in/alexmorgan
  ]
]

#section_heading("Professional Summary")
Senior Systems Engineer with 7+ years of experience architecting high-throughput event processing pipelines and distributed ledger services. Expert in Go, Kafka, and Kubernetes with proven track record scaling architectures to 50k+ events/sec.

#section_heading("Core Competencies & Technical Skills")
- *Languages:* Go (Golang), Python, SQL, Rust
- *Distributed Systems:* Apache Kafka, Kubernetes, gRPC, Docker, RabbitMQ
- *Cloud & Data Platforms:* AWS (ECS, Lambda, RDS), PostgreSQL, Redis, Terraform

#section_heading("Professional Experience")
#exp_item(
  "Acme Cloud Inc",
  "San Francisco, CA",
  "Lead Backend Engineer",
  "Jan 2022 - Present",
  (
    "Architected distributed event ledger processing 50k+ events/sec utilizing Go and Kafka, improving transaction throughput by 68%.",
    "Engineered zero-downtime database migration for 12TB PostgreSQL cluster with zero SLA breaches across 4.2M active accounts.",
    "Optimized AWS Lambda cold-start overhead by 45% through custom Go runtime compilation and connection pooling.",
    "Mentored team of 6 engineers on event-driven microservices architecture, reducing release cycle time from 14 days to 4 hours."
  )
)

#section_heading("Education")
#grid(
  columns: (1fr, auto),
  text(weight: "bold")[UC Berkeley],
  text(style: "italic")[Berkeley, CA]
)
#grid(
  columns: (1fr, auto),
  text(style: "italic")[B.S. in Computer Science],
  text(style: "italic")[2015 - 2019]
)
"""

    def _mock_critic_response(self, text: str) -> str:
        return json.dumps({
            "overall_score": 93,
            "passed": True,
            "ats_keyword_pillar": {
                "score": 24,
                "status": "PASSED",
                "feedback": "Strong coverage of Go, Kafka, K8s, and event-driven patterns.",
                "missing_elements": []
            },
            "metric_density_pillar": {
                "score": 23,
                "status": "PASSED",
                "feedback": "86% of bullets have measured quantitative metrics using Google X-Y-Z formula.",
                "missing_elements": []
            },
            "human_tone_pillar": {
                "score": 19,
                "status": "PASSED",
                "feedback": "Natural technical authority, zero robotic clichés or AI buzzwords.",
                "missing_elements": []
            },
            "plausibility_pillar": {
                "score": 19,
                "status": "PASSED",
                "feedback": "Grounded in historical tenure and plausible tech extensions.",
                "missing_elements": []
            },
            "page_budget_pillar": {
                "score": 10,
                "status": "PASSED",
                "feedback": "Document strictly satisfies page budget with clean vertical margins.",
                "missing_elements": []
            },
            "critique_for_generator": ""
        }, indent=2)
