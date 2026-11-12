"""Structured resume content shared by the fixed renderers."""

from pydantic import BaseModel, ConfigDict, Field, StringConstraints
from typing import Annotated

Text = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=500)]


class Position(BaseModel):
    title: Text
    employer: Text
    location: str = ""
    dates: str = ""


class ResumeFacts(BaseModel):
    name: Text
    headline: str = ""
    contact: str = ""
    education: list[Text] = Field(default_factory=list)
    positions: list[Position] = Field(min_length=1)


class SkillGroup(BaseModel):
    category: Text
    skills: Text


class TailoredContent(BaseModel):
    model_config = ConfigDict(extra="forbid")

    summary: list[Text] = Field(min_length=9, max_length=9)
    skills: list[SkillGroup] = Field(min_length=1)
    experience: list[Annotated[list[Text], Field(min_length=10, max_length=10)]]

    def validate_positions(self, count: int) -> None:
        if len(self.experience) != count:
            raise ValueError("Return one experience group per source position.")
        for group in [self.summary, *self.experience]:
            if len({bullet.casefold() for bullet in group}) != len(group):
                raise ValueError("Each section must contain distinct bullets.")
