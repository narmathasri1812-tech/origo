
from fastapi import HTTPException
from pydantic import BaseModel, ConfigDict, Field

from app.services.ideas import Label, Paragraph
from app.services.provider import structured

WEIGHTS = {"differentiation": 35, "impact": 25, "feasibility": 25, "validation": 15}


class Rating(BaseModel):
    value: int = Field(ge=1, le=5)
    reason: Paragraph


class Rubric(BaseModel):
    differentiation: Rating
    impact: Rating
    feasibility: Rating
    validation: Rating


class Finding(BaseModel):
    model_config = ConfigDict(extra="forbid")
    evidence_ids: list[str] = Field(min_length=1, max_length=5)
    observation: Paragraph
    gap: Paragraph
    improvement: Paragraph
    benefit: Paragraph
    validation: Paragraph
    uncertainty: Paragraph
    ratings: Rubric | None = None


class Option(BaseModel):
    model_config = ConfigDict(extra="forbid")
    name: Label
    feature: Label
    change: Paragraph
    data: Paragraph
    limitation: Paragraph
    validation: Paragraph
    evidence_ids: list[str] = Field(min_length=1, max_length=5)


class Options(BaseModel):
    alternatives: list[Option] = Field(min_length=2, max_length=3)


def index(ratings):
    if not ratings:
        return None
    return round(sum(getattr(ratings, key).value * weight for key, weight in WEIGHTS.items()) / 100, 2)


def validate_links(ids, allowed):
    if not ids or not set(ids).issubset(allowed):
        raise HTTPException(502, "The generated assessment cited unknown evidence. Please retry.")


def context(brief, profile, ranked, records):
    sources = {r.source_id: r for r in records}
    evidence = [dict(**row, title=sources[row["source_id"]].title[:240],
                     excerpt=sources[row["source_id"]].excerpt[:600]) for row in ranked[:5]]
    return {"brief": brief, "profile": profile, "evidence": evidence}


def generate(config, payload, schema, task):
    instruction = task + (" Cite only exact supplied source_id values. Link observations to the "
                          "evidence, express uncertainty and never claim originality.")
    return structured(config, instruction, schema, payload)


def assess(config, payload):
    evidence = payload["evidence"]
    relevant = [row for row in evidence if row["score"] is not None and len(row["excerpt"].strip()) >= 40
                and (len(row["overlap"]) >= 2 or row["matched"] or row["score"] >= .6)]
    sufficient = len(relevant) >= 2 and bool(payload["profile"].get("skills"))
    if not config.mock_ai:
        finding = generate(config, payload, Finding,
            "Assess differentiation, user benefit, feasibility and validation. Rate each 1–5 with reasons "
            "only if evidence and profile support all ratings. Otherwise set ratings to null.")
    else:
        focus = (relevant or evidence)[:2]
        missing = next((f for r in focus for f in r["differences"]), None)
        feature = missing or payload["brief"]["features"][0]
        finding = Finding(
            evidence_ids=[row["source_id"] for row in focus],
            observation=(f'The first cited record shares these terms: {", ".join(focus[0]["overlap"])}.'
                         if focus[0]["overlap"] else "No shared terms in the first cited record."),
            gap=(f'At least one cited summary lacks the full wording of “{feature}”. Check its full description.'
                 if missing else f'How well “{feature}” works for beginners is still unverified.'),
            improvement=f'Prototype a guided first use of “{feature}” with an optional explanation.',
            benefit="New users may need fewer attempts to complete the task.",
            validation="Compare completion time and error counts with and without guidance on the same task.",
            uncertainty="Limited metadata cannot establish whether a feature exists or whether users benefit.",
            ratings=Rubric(
                differentiation=Rating(value=3 if missing else 2, reason="A wording difference is weak evidence of a design difference." if missing else "The cited metadata already contains the feature terms."),
                impact=Rating(value=2, reason="The proposed benefit has no user observations yet."),
                feasibility=Rating(value=3, reason="A single guided flow limits implementation scope. Skill and time estimates need review."),
                validation=Rating(value=4, reason="The task has a comparison condition and two measurable outcomes. Recruitment is unresolved.")
            ) if sufficient else None)
    validate_links(finding.evidence_ids, {r["source_id"] for r in evidence})
    if not sufficient or len(set(finding.evidence_ids) & {r["source_id"] for r in relevant}) < 2:
        finding.ratings = None
    return finding.model_dump(), index(finding.ratings)


def refine(config, payload, finding):
    if not config.mock_ai:
        options = generate(config, dict(**payload, assessment=finding), Options,
            "Suggest 2–3 distinct, feasible additions to the brief that address the identified gap. "
            "Specify what changes, why it helps, the data needed, limitations and a validation plan.")
    else:
        profile = payload["profile"]
        skills = ", ".join(s["name"] for s in profile.get("skills", [])[:3])
        scope = f" Start with a small prototype using familiar skills ({skills})." if skills else " Start with a paper prototype."
        ids = finding["evidence_ids"]
        candidates = [
            Option(name="Guided first use", feature="Optional step-by-step walkthrough",
                   change=finding["improvement"] + scope,
                   data="A sample task, step labels and consented task completion times.",
                   limitation="Guidance may slow experienced users.", validation=finding["validation"],
                   evidence_ids=ids),
            Option(name="Feedback after each task", feature="Optional difficulty feedback after task completion",
                   change="Test the suspected gap by asking where users struggled instead of adding instructions upfront." + scope,
                   data="Anonymous difficulty ratings and step identifiers.",
                   limitation="Voluntary ratings may overrepresent strong opinions.",
                   validation="Compare reported difficulty with observed retries for each step.",
                   evidence_ids=ids),
            Option(name="Practice without saving", feature="Reversible practice mode with example data",
                   change="Let beginners rehearse the proposed task without modifying saved work." + scope,
                   data="Synthetic examples and a list of common task errors.",
                   limitation="Practice data may not reflect real tasks.",
                   validation="Compare first-attempt errors with and without rehearsal.", evidence_ids=ids),
            Option(name="Task recovery", feature="Checkpoint and resume interrupted tasks",
                   change="Help users recover from interruptions during the proposed workflow." + scope,
                   data="Temporary task states and an interruption scenario.",
                   limitation="Saved state may become outdated.",
                   validation="Measure steps repeated after a simulated interruption.", evidence_ids=ids),
        ]
        existing = {f.casefold() for f in payload["brief"]["features"]}
        available = [item for item in candidates if item.feature.casefold() not in existing]
        if len(available) < 2:
            raise HTTPException(422, "Local options exhausted. Review the current scope before refining again.")
        options = Options(alternatives=available[:2])
    allowed = {r["source_id"] for r in payload["evidence"]}
    features = {f.casefold() for f in payload["brief"]["features"]}
    for option in options.alternatives:
        validate_links(option.evidence_ids, allowed)
        if option.feature.casefold() in features:
            raise HTTPException(422, "A suggested feature already exists. Edit the brief or regenerate.")
        features.add(option.feature.casefold())
    return options.model_dump()
