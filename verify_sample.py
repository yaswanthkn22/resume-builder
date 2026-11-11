"""Verification script to generate a complete sample vector PDF."""

import asyncio
import os
from src.models.profile import BaseProfile, WorkExperience, Skill, Education
from src.models.options import TailorOptions
from src.pipeline.orchestrator import ResumeOrchestrator


async def main():
    profile = BaseProfile(
        fullName="Alex Morgan",
        phone="+1-555-0199",
        email="alex.morgan.jobs@gmail.com",
        currentLocation="San Francisco, CA",
        yearsOfExperience=7,
        professionalSummary="Senior Backend Engineer with 7 years of experience building distributed systems in Go, Python, and AWS.",
        targetTitles=["Senior Backend Engineer", "Staff Engineer"],
        workExperiences=[
            WorkExperience(
                company="Acme Cloud Inc",
                title="Lead Backend Engineer",
                startDate="2022-01-01",
                isCurrent=True,
                bullets=[
                    "Built event stream platform handling 50k events/sec with Kafka and Go",
                    "Reduced AWS Lambda cold starts by 45%",
                    "Engineered zero-downtime database migration for 12TB PostgreSQL cluster"
                ],
                technologiesUsed=["Go", "Kafka", "PostgreSQL", "AWS"]
            )
        ],
        skills=[
            Skill(name="Go", category="Languages"),
            Skill(name="Kafka", category="Distributed Systems"),
            Skill(name="Kubernetes", category="DevOps"),
            Skill(name="AWS", category="Cloud")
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

    jd = "We are seeking a Senior Distributed Systems Engineer to scale our core event ledger. Must have 5+ years with Go, Kafka, Kubernetes, and high-throughput databases. Experience with zero-downtime migrations required."
    
    options = TailorOptions(page_target=1, pass_threshold=85, max_retries=2)
    orchestrator = ResumeOrchestrator()

    print("Running Resume Builder Pipeline...")
    result = await orchestrator.run(base_profile=profile, job_description=jd, options=options)

    print("Pipeline Execution Completed!")
    print(f"Overall Quality Score: {result.audit_report.overall_score}/100")
    print(f"Passed: {result.audit_report.passed}")
    print(f"Rendered Page Count: {result.page_count}")
    print(f"Iterations Required: {result.iterations_required}")
    print(f"Compilation Time: {result.compilation_time_ms} ms")
    print(f"Summary: {result.evaluation_summary}")

    output_pdf_path = "sample_output.pdf"
    with open(output_pdf_path, "wb") as f:
        f.write(result.pdf_bytes)
    print(f"Wrote generated vector PDF to {output_pdf_path} ({len(result.pdf_bytes)} bytes)")


if __name__ == "__main__":
    asyncio.run(main())
