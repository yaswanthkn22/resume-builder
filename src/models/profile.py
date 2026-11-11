"""Candidate profile data models with camelCase and snake_case support."""

from typing import List, Optional
from pydantic import BaseModel, ConfigDict, Field


class WorkExperience(BaseModel):
    model_config = ConfigDict(populate_by_name=True)

    company: str
    title: str
    start_date: Optional[str] = Field(default=None, alias="startDate")
    end_date: Optional[str] = Field(default=None, alias="endDate")
    is_current: bool = Field(default=False, alias="isCurrent")
    location: Optional[str] = None
    bullets: List[str] = Field(default_factory=list)
    technologies_used: List[str] = Field(default_factory=list, alias="technologiesUsed")


class Skill(BaseModel):
    model_config = ConfigDict(populate_by_name=True)

    name: str
    category: Optional[str] = "General"


class Education(BaseModel):
    model_config = ConfigDict(populate_by_name=True)

    institution: str
    degree: str
    field_of_study: Optional[str] = Field(default=None, alias="fieldOfStudy")
    start_year: Optional[int] = Field(default=None, alias="startYear")
    end_year: Optional[int] = Field(default=None, alias="endYear")


class Project(BaseModel):
    model_config = ConfigDict(populate_by_name=True)

    name: str
    description: Optional[str] = None
    url: Optional[str] = None
    bullets: List[str] = Field(default_factory=list)
    technologies_used: List[str] = Field(default_factory=list, alias="technologiesUsed")


class Certification(BaseModel):
    model_config = ConfigDict(populate_by_name=True)

    name: str
    issuer: Optional[str] = None
    year: Optional[int] = None
    url: Optional[str] = None


class BaseProfile(BaseModel):
    model_config = ConfigDict(populate_by_name=True)

    full_name: str = Field(alias="fullName")
    phone: Optional[str] = None
    email: str
    current_location: Optional[str] = Field(default=None, alias="currentLocation")
    linkedin_url: Optional[str] = Field(default=None, alias="linkedinUrl")
    github_url: Optional[str] = Field(default=None, alias="githubUrl")
    portfolio_url: Optional[str] = Field(default=None, alias="portfolioUrl")
    years_of_experience: int = Field(default=5, alias="yearsOfExperience")
    professional_summary: Optional[str] = Field(default=None, alias="professionalSummary")
    target_titles: List[str] = Field(default_factory=list, alias="targetTitles")
    work_experiences: List[WorkExperience] = Field(default_factory=list, alias="workExperiences")
    skills: List[Skill] = Field(default_factory=list)
    educations: List[Education] = Field(default_factory=list)
    projects: List[Project] = Field(default_factory=list)
    certifications: List[Certification] = Field(default_factory=list)
