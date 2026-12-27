from datetime import date, timedelta
from typing import Literal

from fastapi import HTTPException
from pydantic import BaseModel, ConfigDict, Field

from app.services.ideas import Label, Paragraph


class PlanDraft(BaseModel):
    scope: Paragraph
    mvp: list[Label] = Field(min_length=1, max_length=12)
    enhancements: list[Label] = Field(min_length=1, max_length=12)
    modules: list[Label] = Field(min_length=1, max_length=16)
    stack: Paragraph
    architecture: Paragraph
    data: Paragraph
    dependencies: Paragraph
    risks: Paragraph
    hours: int = Field(ge=1, le=4000)


class Step(BaseModel):
    model_config = ConfigDict(extra="forbid")
    milestone: Label
    title: Label
    description: Paragraph
    priority: Literal["high", "medium", "low"]
    hours: int = Field(ge=1, le=500)
    criteria: Paragraph


class Sequence(BaseModel):
    steps: list[Step] = Field(min_length=2, max_length=20)


class TaskInput(Step):
    status: Literal["todo", "doing", "blocked", "done"] = "todo"
    due_date: date
    dependency_ids: list[int] = Field(default_factory=list, max_length=60)
    notes: str = Field(default="", max_length=2000)
    blocker: str = Field(default="", max_length=500)


def draft(payload):
    brief = payload["brief"]
    features = brief["features"]
    skills = {s["name"].lower() for s in payload["constraints"].get("skills", [])}
    ui = "React" if "react" in skills else "HTML and JavaScript"
    return dict(scope=brief["abstract"], mvp=features[:2],
                enhancements=features[2:] or ["Export a summary of recent activity"],
                modules=["Input validation", *features[:2], "Data access", "Evaluation"],
                stack=f"{ui} for the interface, Python and FastAPI for validation, SQLite for a local prototype. "
                      "A single API and local storage keep setup costs low.",
                architecture="The browser submits input to an API. A service validates domain rules before storage.",
                data=f"Prepare synthetic examples for {features[0]}, with expected inputs, outputs and error cases.",
                dependencies="Confirm the input format and sample data before connecting the interface to the API.",
                risks="Limit initial scope to one user journey. Check consent and access before collecting real data.",
                hours=12 + 8 * len(features[:2]))


def sequence(plan):
    def step(stage, title, description, hours, criteria, priority="high"):
        return dict(milestone=stage, title=title, description=description, hours=hours,
                    criteria=criteria, priority=priority)
    steps = [step("1 · Define", "Prepare sample inputs", plan["data"], 4,
                  "Document one normal case, one empty case and one invalid case.")]
    for feature in plan["mvp"]:
        steps.append(step("2 · Build", ("Implement " + feature)[:120], feature, 8,
                          "Demonstrate the feature with the three documented examples."))
    steps.extend([
        step("3 · Verify", "Check the complete workflow", plan["architecture"], 5,
             "Record expected and actual outcomes and resolve critical defects."),
        step("4 · Deliver", "Prepare the project demonstration", "Capture the final workflow and document limitations.",
             3, "A peer can repeat the demonstration from written instructions.", "medium")])
    return {"steps": steps}


def schedule(hours, capacity, start):
    return start + timedelta(days=max(1, (hours * 7 + capacity - 1) // capacity))


def validate(rows):
    graph = {row.id: set(row.dependency_ids) for row in rows}
    done = {row.id for row in rows if row.status == "done"}
    visited = set()

    def visit(key, active):
        if key not in graph:
            raise HTTPException(422, "Choose prerequisites from this roadmap.")
        if key in active:
            raise HTTPException(422, "These prerequisites would create a cycle.")
        if key in visited:
            return
        for dep in graph[key]:
            visit(dep, active | {key})
        visited.add(key)

    for row in rows:
        visit(row.id, set())
        if row.id in done and not graph[row.id] <= done:
            raise HTTPException(409, "Complete prerequisites first or reopen dependent tasks.")
        if row.status == "blocked" and not row.blocker.strip():
            raise HTTPException(422, "Describe what is blocking this task.")
