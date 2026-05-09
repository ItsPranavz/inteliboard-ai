"""JSON schemas for the LLM's structured output (planning + code-gen phases)."""

# Schema for the planning phase: brainstormed approaches + selected plan.
PLAN_SCHEMA: dict = {
    "name": "explainer_plan",
    "strict": True,
    "schema": {
        "type": "object",
        "additionalProperties": False,
        "required": [
            "concept_summary",
            "target_audience",
            "approaches",
            "selected_approach_index",
            "selection_rationale",
            "plan",
        ],
        "properties": {
            "concept_summary": {
                "type": "string",
                "description": "One-sentence summary of what we're explaining and the central insight.",
            },
            "target_audience": {
                "type": "string",
                "description": "Who this video is for — derived from the chosen difficulty level.",
            },
            "approaches": {
                "type": "array",
                "minItems": 5,
                "maxItems": 10,
                "items": {
                    "type": "object",
                    "additionalProperties": False,
                    "required": [
                        "name",
                        "entry_hook",
                        "core_visualization",
                        "rationale",
                        "best_for_difficulty",
                    ],
                    "properties": {
                        "name": {"type": "string"},
                        "entry_hook": {
                            "type": "string",
                            "description": "What the first 5-10 seconds shows / says.",
                        },
                        "core_visualization": {
                            "type": "string",
                            "description": "1-3 specific Manim-friendly visualization techniques.",
                        },
                        "rationale": {
                            "type": "string",
                            "description": "Why this approach works — cite a Mayer/CLT/CPA principle.",
                        },
                        "best_for_difficulty": {
                            "type": "string",
                            "enum": ["beginner", "intermediate", "advanced", "any"],
                        },
                    },
                },
            },
            "selected_approach_index": {
                "type": "integer",
                "minimum": 0,
                "description": "Index of the approach chosen (must be a valid index into approaches).",
            },
            "selection_rationale": {
                "type": "string",
                "description": "Why this approach beats the others given the user's difficulty/length/style.",
            },
            "plan": {
                "type": "object",
                "additionalProperties": False,
                "required": ["title", "estimated_duration_s", "sections"],
                "properties": {
                    "title": {
                        "type": "string",
                        "description": "Short on-screen title for the video.",
                    },
                    "estimated_duration_s": {
                        "type": "number",
                        "minimum": 15,
                        "maximum": 120,
                        "description": (
                            "Total scene duration in seconds. Must lie in the user's "
                            "chosen length band: short=15-30s, medium=30-60s, long=60-120s. "
                            "Hard maximum is 120s — longer videos lose coherence."
                        ),
                    },
                    "sections": {
                        "type": "array",
                        "minItems": 2,
                        "items": {
                            "type": "object",
                            "additionalProperties": False,
                            "required": [
                                "name",
                                "duration_s",
                                "visualization",
                                "caption",
                                "narration",
                            ],
                            "properties": {
                                "name": {"type": "string"},
                                "duration_s": {
                                    "type": "number",
                                    "minimum": 3,
                                    "maximum": 120,
                                },
                                "visualization": {
                                    "type": "string",
                                    "description": "What is drawn / animated in this section, in concrete Manim terms.",
                                },
                                "caption": {
                                    "type": "string",
                                    "description": "On-screen text label for this section.",
                                },
                                "narration": {
                                    "type": "string",
                                    "description": "Spoken sentence(s) for this section. Plain English with math read aloud.",
                                },
                            },
                        },
                    },
                },
            },
        },
    },
}


# Schema for the code-gen phase: scene_name + python_code + narration.
MANIM_SCENE_SCHEMA: dict = {
    "name": "manim_scene",
    "strict": True,
    "schema": {
        "type": "object",
        "additionalProperties": False,
        "required": ["scene_name", "python_code", "narration"],
        "properties": {
            "scene_name": {
                "type": "string",
                "pattern": "^[A-Z][A-Za-z0-9]*$",
                "description": (
                    "PascalCase Python class name for the Scene subclass. "
                    "Must match ^[A-Z][A-Za-z0-9]*$ — no spaces, no underscores."
                ),
            },
            "python_code": {
                "type": "string",
                "description": (
                    "Complete Manim Community Edition v0.20.1 file contents. "
                    "Must start with `from manim import *` and define exactly one "
                    "class extending Scene named scene_name. No `if __name__ == \"__main__\"` block. "
                    "Implement the supplied plan section by section, in order."
                ),
            },
            "narration": {
                "type": "string",
                "description": (
                    "Concatenation of the plan's section narrations, joined into one "
                    "continuous voiceover script. Plain English, math read aloud "
                    "('a squared plus b squared equals c squared', not 'a^2 + b^2 = c^2'). "
                    "Word count must match the planned duration at ~150 wpm."
                ),
            },
        },
    },
}
