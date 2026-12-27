from io import BytesIO
from pathlib import Path
from typing import Literal

import reportlab
from pydantic import BaseModel, ConfigDict, Field
from reportlab.lib.pagesizes import A4
from reportlab.lib.utils import simpleSplit
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.pdfgen.canvas import Canvas

from app.services.ideas import Paragraph


class Question(BaseModel):
    model_config = ConfigDict(extra="forbid")
    mode: Literal["project", "code"] = "project"
    question: Paragraph
    language: str = Field(default="", max_length=60)
    file: str = Field(default="", max_length=240)
    code: str = Field(default="", max_length=8000)
    error: str = Field(default="", max_length=2000)
    intended: str = Field(default="", max_length=1200)


class Reply(BaseModel):
    answer: Paragraph
    assumptions: Paragraph
    action: Paragraph
    verification: Paragraph
    code: str = Field(default="", max_length=6000)


def respond(payload):
    query = payload["request"]
    brief = payload["brief"]
    feature = brief["features"][0]
    progress = payload["progress"]
    if query["mode"] == "project":
        question = query["question"].lower()
        if "test" in question:
            answer = f"Test {feature} with a normal input, an empty input and a boundary case."
        elif "stack" in question and payload["plan"]:
            answer = payload["plan"]["stack"]
        elif "scope" in question:
            answer = brief["abstract"]
        else:
            answer = (f"For {brief['title']}, {progress['done']} of {progress['total']} tasks are complete. "
                      f"Start with a small demonstration of {feature}.")
        return dict(answer=answer, assumptions="Local template using the current brief and saved task status.",
                    action=progress["next"] if progress["total"] else "Create a plan and generate a roadmap.",
                    verification="Compare the demonstration with the feature requirements and record unresolved issues.")
    language = query["language"].strip().lower()
    issue = (query["error"] + " " + query["question"]).lower()
    snippet = ""
    if language in ("python", "py") and "zerodivision" in issue:
        answer = "A divisor may be zero. Handle that case before calculating the ratio."
        snippet = 'if denominator == 0:\n    raise ValueError("A nonzero denominator is required")\nratio = numerator / denominator'
    elif language in ("python", "py") and "keyerror" in issue:
        answer = "The requested dictionary key may be absent. Validate the key before lookup."
        snippet = 'if key not in data:\n    raise ValueError("Missing required field")\nvalue = data[key]'
    elif language in ("javascript", "typescript", "js", "ts") and "undefined" in issue:
        answer = "A value may be missing before property access. Inspect its source and add a guard."
        snippet = 'if (value == null) {\n  throw new Error("Missing required value");\n}'
    else:
        answer = "This local template cannot diagnose the snippet. Isolate the first failing expression and compare its inputs with the expected types."
    return dict(answer=answer, assumptions="Illustrative guidance only. The snippet was not executed.",
                action=f"Check {query['file'] or 'the affected file'} against the expected behavior for {feature}. Adapt any example names before use.",
                verification="Reproduce the error locally, then test the original input, a valid input and an empty input.",
                code=snippet)


class Sections(BaseModel):
    abstract: Paragraph
    problem: Paragraph
    objectives: Paragraph
    requirements: Paragraph
    architecture: Paragraph
    modules: Paragraph
    test_plan: Paragraph
    limitations: Paragraph


def document(payload):
    brief = payload["brief"]
    plan = payload["plan"] or {}
    features = brief["features"]
    return dict(abstract=brief["abstract"], problem=brief["problem"],
                objectives="Develop and evaluate " + ", ".join(features) + ".",
                requirements="\n".join("- Support " + f for f in features),
                architecture=plan.get("architecture", "Architecture is undecided. Review the project plan."),
                modules=", ".join(plan.get("modules", features)),
                test_plan="Check each requirement with typical, invalid and boundary inputs. Document expected and observed behavior separately.",
                limitations=plan.get("risks", "Scope and resource estimates require review. No evaluation results are claimed."))


def markdown(title, sections, references, model):
    labels = ["Abstract", "Problem statement", "Objectives", "Requirements", "Architecture",
              "Modules", "Test plan", "Limitations"]
    parts = ["# " + title, f"Draft · {model} · Review before submission."]
    for label, value in zip(labels, sections.model_dump().values()):
        parts.append("## " + label + "\n\n" + value)
    parts.append("## References\n\n" + ("\n".join(
        f"- {r.title} — {r.url}" for r in references) or "No sources saved for this revision."))
    return "\n\n".join(parts)


fonts = Path(reportlab.__file__).parent / "fonts"
pdfmetrics.registerFont(TTFont("Vera", str(fonts / "Vera.ttf")))
pdfmetrics.registerFont(TTFont("VeraBold", str(fonts / "VeraBd.ttf")))


def pdf(body):
    stream = BytesIO()
    canvas = Canvas(stream, pagesize=A4)
    width, height = A4
    y = height - 54
    for line in body.splitlines():
        heading = line.startswith(("# ", "## "))
        face, size = ("VeraBold", 14) if heading else ("Vera", 10)
        text = line.lstrip("# ") if heading else line
        for fragment in simpleSplit(text, face, size, width - 108) or [""]:
            while True:
                end = min(len(fragment), 120)
                while end > 1 and pdfmetrics.stringWidth(fragment[:end], face, size) > width - 108:
                    end -= 1
                if y < 54:
                    canvas.showPage()
                    y = height - 54
                canvas.setFont(face, size)
                canvas.drawString(54, y, fragment[:end])
                y -= size + 5
                fragment = fragment[end:]
                if not fragment:
                    break
    canvas.save()
    return stream.getvalue()
