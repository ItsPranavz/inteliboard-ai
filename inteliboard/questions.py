"""Interactive Q&A: ask 4-5 clarifying questions before planning + code-gen.

The user's answers become extra context for the planning phase, letting the
LLM narrow in on what the user actually wants. Each question has 2-3
multiple-choice options plus a free-text fallback.
"""

from __future__ import annotations

from typing import Any

from openai import OpenAI

from ._call import call_json
from .planning import DEFAULT_PLANNING_MODEL  # noqa: F401  (re-exported for callers)


_QUESTIONS_SCHEMA: dict[str, Any] = {
    "name": "explainer_questions",
    "strict": True,
    "schema": {
        "type": "object",
        "additionalProperties": False,
        "required": ["questions"],
        "properties": {
            "questions": {
                "type": "array",
                "minItems": 4,
                "maxItems": 5,
                "items": {
                    "type": "object",
                    "additionalProperties": False,
                    "required": ["text", "options", "purpose"],
                    "properties": {
                        "text": {
                            "type": "string",
                            "description": "The question text — short, clear, single-sentence.",
                        },
                        "options": {
                            "type": "array",
                            "minItems": 2,
                            "maxItems": 3,
                            "items": {"type": "string"},
                            "description": "2-3 distinct, concrete answer options. The user can also free-text.",
                        },
                        "purpose": {
                            "type": "string",
                            "description": "One short clause naming what this question helps decide internally.",
                        },
                    },
                },
            },
        },
    },
}


_SYSTEM_PROMPT = """\
You are an educational designer helping refine the brief for a 3Blue1Brown-style
explainer video before any planning or rendering happens. The user has given a
topic and high-level settings (difficulty, length, style). Your job is to ask
the user 4-5 simple, focused clarifying questions whose answers will narrow
the explanation in the most useful way.

═════════════════════════════════════════════════════════════════════════
RULES FOR THE QUESTIONS
═════════════════════════════════════════════════════════════════════════
1. Each question must be answerable in one sentence by a non-expert.
2. Each question gets 2-3 distinct concrete options. Avoid generic vague
   options like "either is fine" — every option should produce a
   meaningfully different video.
3. The questions together should cover decisions like:
   • Which aspect / sub-topic to focus on
   • Which concrete example, analogy, or scenario to ground in
   • Prior knowledge level / what to assume the viewer knows
   • Visual emphasis (formula-heavy vs diagram-heavy vs analogy)
   • Anything specific to include or specifically skip
4. Skip questions whose answers are already obvious from the user's
   topic + difficulty + length + style settings.
5. Do NOT ask about the difficulty, length, or style — those are already
   fixed by the user's UI selections.
6. Order questions from most to least important — the user may answer 3
   of 5 and we should still get value from the top ones.

═════════════════════════════════════════════════════════════════════════
OUTPUT
═════════════════════════════════════════════════════════════════════════
Return JSON only. No prose, no markdown fences.
{"questions": [{"text": str, "options": [str, str, str], "purpose": str}]}
"""


def make_questions(
    client: OpenAI,
    model: str,
    user_prompt: str,
    *,
    difficulty: str = "intermediate",
    length: str = "auto",
    style: str = "auto",
    timeout: float = 60.0,
    max_tokens: int = 2000,
) -> list[dict[str, Any]]:
    """Generate 4-5 multiple-choice questions to refine the user's prompt.

    Returns a list of `{"text": str, "options": [str, ...], "purpose": str}`.
    """
    messages = [
        {"role": "system", "content": _SYSTEM_PROMPT},
        {
            "role": "user",
            "content": (
                f"Topic: {user_prompt}\n"
                f"Difficulty: {difficulty}\n"
                f"Length: {length}\n"
                f"Style: {style}\n\n"
                "Generate 4-5 clarifying questions per the rules. JSON only."
            ),
        },
    ]
    data = call_json(
        client,
        model=model,
        messages=messages,
        schema=_QUESTIONS_SCHEMA,
        subtitle="questions",
        temperature=0.5,
        timeout=timeout,
        max_tokens=max_tokens,
    )
    return list(data.get("questions", []))


def format_answers(answers: list[dict[str, str]]) -> str:
    """Render a list of {q, a} pairs as a context block for planning.

    Empty list returns "" so the planning prompt is unchanged when Q&A was
    skipped.
    """
    answers = [a for a in answers if a.get("a", "").strip()]
    if not answers:
        return ""
    lines = [
        "USER PREFERENCES (from clarifying Q&A — honour these in the plan):"
    ]
    for i, qa in enumerate(answers, 1):
        q = qa.get("q", "").strip()
        a = qa.get("a", "").strip()
        lines.append(f"  {i}. Q: {q}")
        lines.append(f"     A: {a}")
    return "\n".join(lines)


def prompt_user_in_terminal(questions: list[dict[str, Any]]) -> list[dict[str, str]]:
    """Walk the user through the questions interactively at the CLI.

    For each question, print the options and accept either a number, a
    custom answer, or empty to skip. Returns the answer list ready for
    `format_answers`.
    """
    if not questions:
        return []
    print()
    print("=" * 70)
    print("Refining your prompt — answer 3-5 of these to focus the explanation.")
    print("Pick a numbered option, type your own answer, or press Enter to skip.")
    print("=" * 70)
    answers: list[dict[str, str]] = []
    for i, q in enumerate(questions, 1):
        print()
        print(f"Q{i}: {q['text']}")
        for j, opt in enumerate(q.get("options", []), 1):
            print(f"   {j}) {opt}")
        choice = input("Your answer: ").strip()
        if not choice:
            continue
        if choice.isdigit():
            idx = int(choice) - 1
            if 0 <= idx < len(q.get("options", [])):
                answers.append({"q": q["text"], "a": q["options"][idx]})
                continue
        answers.append({"q": q["text"], "a": choice})
    print()
    return answers
