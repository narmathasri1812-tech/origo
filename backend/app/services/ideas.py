from datetime import date
from typing import Annotated, Literal

from pydantic import BaseModel, ConfigDict, Field, StringConstraints
from app.services.provider import structured

Label = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=120)]
Paragraph = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=1600)]


class Brief(BaseModel):
    model_config = ConfigDict(extra="forbid")
    title: Label
    domain: Label
    sdg: int = Field(ge=1, le=17)
    problem: Paragraph
    abstract: Paragraph
    features: list[Label] = Field(min_length=1, max_length=12)


class Idea(Brief):
    difficulty: Literal["Beginner", "Intermediate", "Advanced"]
    hours: int = Field(ge=1, le=2000)
    skills: list[Label] = Field(min_length=1, max_length=8)
    resources: Paragraph
    evaluation: Paragraph
    alignment: Paragraph


class Suggestions(BaseModel):
    ideas: list[Idea] = Field(min_length=3, max_length=5)


def mock(profile):
    topic = (profile["interests"] or profile["domains"] or ["student learning"])[0]
    domain = (profile["domains"] or [topic])[0]
    templates = [
        ("Resource finder", "Students struggle to locate suitable learning material.",
         "Index openly licensed study resources and rank them by topic.",
         ["Topic filters", "Reading list"], ["HTML", "JavaScript"], 18,
         "Check whether students find a relevant resource within three searches."),
        ("Practice planner", "Students lose track of topics that need more practice.",
         "Schedule short practice sessions from self-assessed confidence.",
         ["Practice queue", "Weekly review"], ["Python", "SQL"], 32,
         "Compare scheduled reviews against expected dates for ten sample histories."),
        ("Peer mentoring directory", "Students need help finding peers with complementary skills.",
         "Match opt-in mentoring offers to requested skills and availability.",
         ["Skill matching", "Schedule overlap"], ["React", "SQL", "Python"], 48,
         "Check suggested pairs against manually reviewed sample schedules."),
        ("Quiz feedback explorer", "Instructors struggle to identify common misconceptions.",
         "Group anonymous answers by learning objective and highlight error patterns.",
         ["CSV import", "Error breakdown"], ["Python", "Pandas"], 40,
         "Compare topic totals with hand-counted outcomes on a synthetic quiz."),
    ]
    return Suggestions(ideas=[Idea(
        title=f"{title} for {topic}", domain=domain, sdg=4, problem=problem,
        abstract=f"{solution} Focus on {topic}.", features=features, skills=skills,
        difficulty="Beginner" if hours < 30 else "Intermediate", hours=hours,
        resources="Laptop, free development tools and a small synthetic dataset. No paid hosting assumed.",
        evaluation=evaluation, alignment="SDG 4: Supports access to learning and study support."
    ) for title, problem, solution, features, skills, hours, evaluation in templates])


def generate(profile, settings):
    if settings.mock_ai:
        return mock(profile)
    task = ("Suggest three distinct, feasible software project ideas for this profile. "
            "Use the preferred domain, skills and SDGs. For each idea write a concrete problem, "
            "solution abstract, two features, technology skills, resources, achievable person-hours, "
            "a measurable evaluation plan and SDG rationale. Use different titles and approaches.")
    return structured(settings, task, Suggestions, profile)


def rank(idea, profile):
    known = {s["name"].casefold(): s["proficiency"] for s in profile["skills"]}
    gaps = [s for s in idea.skills if s.casefold() not in known]
    matched = [s for s in idea.skills if s not in gaps]
    levels = {"Beginner": 60, "Intermediate": 85, "Advanced": 100}
    skill = sum(levels[known[s.casefold()]] for s in matched) / len(idea.skills)
    terms = profile["interests"] + profile["domains"]
    text = " ".join([idea.title, idea.abstract, idea.domain, *idea.features]).casefold()
    relevance = 100 * sum(t.casefold() in text for t in terms) / len(terms) if terms else 50
    capacity = None
    if profile["deadline"] and profile["weekly_hours"]:
        days = max(0, (date.fromisoformat(profile["deadline"]) - date.today()).days)
        capacity = int(days / 7 * profile["weekly_hours"] * (profile["team_size"] or 1))
    feasible = 50 if capacity is None else min(100, capacity * 100 / idea.hours)
    if profile["difficulty"] and idea.difficulty != profile["difficulty"]:
        feasible *= 0.75
    learning = 100 if len(gaps) == 1 else 60 if not gaps else 40
    score = round(.30 * skill + .25 * relevance + .25 * feasible + .20 * learning)
    return dict(**idea.model_dump(), score=score, matched=matched, gaps=gaps, capacity=capacity,
                components=[round(skill), round(relevance), round(feasible), learning])
