from datetime import date, datetime
from typing import Annotated, Literal
from pydantic import BaseModel, ConfigDict, Field, StringConstraints, field_validator

ShortText = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=80)]


class Skill(BaseModel):
    name: ShortText
    proficiency: Literal["Beginner", "Intermediate", "Advanced"]


class ProfileIn(BaseModel):
    model_config = ConfigDict(str_strip_whitespace=True, extra="forbid")
    full_name: str = Field(default="", max_length=100)
    institution: str = Field(default="", max_length=150)
    degree: str = Field(default="", max_length=100)
    department: str = Field(default="", max_length=100)
    year: str = Field(default="", max_length=40)
    skills: list[Skill] = Field(default_factory=list, max_length=30)
    interests: list[ShortText] = Field(default_factory=list, max_length=20)
    domains: list[ShortText] = Field(default_factory=list, max_length=15)
    career_goal: str = Field(default="", max_length=500)
    sdgs: list[Annotated[int, Field(ge=1, le=17)]] = Field(default_factory=list, max_length=17)
    difficulty: Literal["", "Beginner", "Intermediate", "Advanced"] = ""
    weekly_hours: int | None = Field(default=None, ge=1, le=168)
    deadline: str = Field(default="", max_length=10)
    budget: int | None = Field(default=None, ge=0, le=1000000)
    team_size: int | None = Field(default=None, ge=1, le=20)

    @field_validator("deadline")
    @classmethod
    def validate_deadline(cls, value):
        if value:
            try:
                if date.fromisoformat(value).isoformat() != value:
                    raise ValueError()
            except ValueError:
                raise ValueError("Choose a valid date.")
        return value

    @field_validator("skills")
    @classmethod
    def unique_skills(cls, value):
        if len({skill.name.casefold() for skill in value}) != len(value):
            raise ValueError("Add each technical skill only once.")
        return value

    @field_validator("interests", "domains", "sdgs")
    @classmethod
    def unique_values(cls, value):
        if len({str(x).casefold() for x in value}) != len(value):
            raise ValueError("Remove duplicate selections.")
        return value


class ProfileOut(ProfileIn):
    updated_at: datetime | None = None
