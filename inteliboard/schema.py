"""JSON schemas for the LLM's structured output (planning + code-gen phases)."""

# Narrative-arc vocabulary shared by approach + plan + section role.
# Five arc shapes the planner must choose from. Each shape implies a different
# pacing/staging pattern that downstream code-gen reads from `role` per section.
NARRATIVE_ARCS = [
    "question-answer",
    "misconception-correction",
    "concrete-general",
    "before-after",
    "zoom-into-structure",
]

# Section-level narrative role. Exactly one section must be the `reveal` (the
# `insight_beat`). The remaining sections scaffold setup → build → payoff.
SECTION_ROLES = ["hook", "setup", "build", "reveal", "payoff", "recap"]

# Manifest mobject roles. The planner commits a typed primitive list per
# section so code-gen doesn't reinvent types/colors/persistence on its own.
MANIFEST_ROLES = ["subject", "reference", "label", "annotation"]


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
            "aha_moment",
            "narrative_arc",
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
            "aha_moment": {
                "type": "string",
                "description": (
                    "ONE sentence stating where the viewer's understanding shifts. "
                    "Must name a concrete visual moment (a morph, a juxtaposition, "
                    "a zoom, a color-coded correspondence) — NOT a generic 'they "
                    "will understand X'. ≤ 30 words. Example: 'Two small squares "
                    "physically slide into the large square, making a² + b² = c² "
                    "visible as area conservation.'"
                ),
            },
            "narrative_arc": {
                "type": "string",
                "enum": NARRATIVE_ARCS,
                "description": (
                    "The shape of the explanation. question-answer = pose a question "
                    "the reveal answers. misconception-correction = name the wrong "
                    "intuition, show why it's wrong. concrete-general = numbers first, "
                    "abstraction emerges. before-after = juxtapose two states. "
                    "zoom-into-structure = wide context → microscope reveal."
                ),
            },
            "approaches": {
                "type": "array",
                "description": "Brainstorm 5-10 distinct approaches before picking one.",
                "items": {
                    "type": "object",
                    "additionalProperties": False,
                    "required": [
                        "name",
                        "entry_hook",
                        "core_visualization",
                        "rationale",
                        "best_for_difficulty",
                        "narrative_arc",
                        "rubric_score",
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
                        "narrative_arc": {
                            "type": "string",
                            "enum": NARRATIVE_ARCS,
                            "description": (
                                "The shape this approach takes. Brainstormed approaches "
                                "should span multiple arcs, not all converge on the same one."
                            ),
                        },
                        "rubric_score": {
                            "type": "object",
                            "additionalProperties": False,
                            "required": [
                                "arc_clarity",
                                "aha_location",
                                "setup_payoff_asymmetry",
                                "prior_state_continuity",
                                "catalog_match",
                                "total",
                            ],
                            "properties": {
                                "arc_clarity": {
                                    "type": "integer",
                                    "description": "Integer 0-2. Distinct hook/build/reveal/payoff vs. flat expository march?",
                                },
                                "aha_location": {
                                    "type": "integer",
                                    "description": "Integer 0-2. Exactly one section qualitatively different (morph/juxtaposition/zoom/color reveal)?",
                                },
                                "setup_payoff_asymmetry": {
                                    "type": "integer",
                                    "description": "Integer 0-2. Does the hook plant a question the reveal answers?",
                                },
                                "prior_state_continuity": {
                                    "type": "integer",
                                    "description": "Integer 0-2. Sections morph from each other rather than hard-cut?",
                                },
                                "catalog_match": {
                                    "type": "integer",
                                    "description": "Integer 0-2. Maps to a pre-validated composition (auto-2 if match-score ≥ 6)?",
                                },
                                "total": {
                                    "type": "integer",
                                    "description": "Integer 0-10. Sum of the five criteria. Selected approach must score ≥ 6.",
                                },
                            },
                        },
                    },
                },
            },
            "selected_approach_index": {
                "type": "integer",
                "description": "Non-negative index of the approach chosen (must score ≥ 6/10 on rubric).",
            },
            "selection_rationale": {
                "type": "string",
                "description": (
                    "MUST: (a) cite the chosen approach's rubric total, (b) name any "
                    "catalog composition it maps to by id, OR (c) begin with "
                    "'overriding catalog because…' if a composition scored ≥ 6 but "
                    "you chose otherwise."
                ),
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
                        "description": (
                            "Total scene duration in seconds (15-120). Must lie in the user's "
                            "chosen length band: short=15-30s, medium=30-60s, long=60-120s. "
                            "Hard maximum is 120s — longer videos lose coherence."
                        ),
                    },
                    "sections": {
                        "type": "array",
                        "description": "At least 2 sections.",
                        "items": {
                            "type": "object",
                            "additionalProperties": False,
                            "required": [
                                "name",
                                "duration_s",
                                "role",
                                "insight_beat",
                                "prior_state",
                                "visualization",
                                "primitive_manifest",
                                "caption",
                                "narration",
                            ],
                            "properties": {
                                "name": {"type": "string"},
                                "duration_s": {
                                    "type": "number",
                                    "description": "Section duration in seconds, between 3 and 120.",
                                },
                                "role": {
                                    "type": "string",
                                    "enum": SECTION_ROLES,
                                    "description": (
                                        "Narrative function of this section. Exactly ONE "
                                        "section in the plan must be `reveal` and have "
                                        "`insight_beat=true`. Pacing rules in MANIM_SKILL §6c "
                                        "key off this field."
                                    ),
                                },
                                "insight_beat": {
                                    "type": "boolean",
                                    "description": (
                                        "True ONLY on the single section that delivers the "
                                        "aha moment. Triggers post-reveal dwell (1.5s of "
                                        "silence after narration) and pacing asymmetry in "
                                        "code-gen. Exactly one section must set this true."
                                    ),
                                },
                                "prior_state": {
                                    "type": "string",
                                    "description": (
                                        "≤ 25 words. What the viewer just understood at the "
                                        "end of the previous section. For section 1, write "
                                        "'(start of video — viewer knows nothing)'. Used by "
                                        "code-gen to decide ReplacementTransform vs. FadeOut "
                                        "between sections."
                                    ),
                                },
                                "visualization": {
                                    "type": "string",
                                    "description": "What is drawn / animated in this section, in concrete Manim terms.",
                                },
                                "primitive_manifest": {
                                    "type": "array",
                                    "description": (
                                        "1-8 items. Typed list of mobjects this section uses. Code-gen "
                                        "executes this contract instead of inventing types/"
                                        "colors. Mark `persists_into_next_section=true` to tell "
                                        "code-gen to use ReplacementTransform rather than "
                                        "FadeOut/FadeIn — preserves visual-metaphor continuity."
                                    ),
                                    "items": {
                                        "type": "object",
                                        "additionalProperties": False,
                                        "required": [
                                            "mobject",
                                            "role",
                                            "color",
                                            "persists_into_next_section",
                                        ],
                                        "properties": {
                                            "mobject": {
                                                "type": "string",
                                                "description": (
                                                    "Manim class name: Axes, MathTex, Tex, Dot, "
                                                    "Circle, Square, Rectangle, Polygon, Arrow, "
                                                    "Line, NumberLine, NumberPlane, Brace, "
                                                    "ValueTracker, etc."
                                                ),
                                            },
                                            "role": {
                                                "type": "string",
                                                "enum": MANIFEST_ROLES,
                                                "description": (
                                                    "subject = the thing being explained. "
                                                    "reference = scaffold (axes, grids). "
                                                    "label = text/equation. "
                                                    "annotation = arrow, brace, indicator."
                                                ),
                                            },
                                            "color": {
                                                "type": "string",
                                                "description": (
                                                    "Manim color constant (BLUE_C, YELLOW_D, "
                                                    "GREEN_E, etc.) or hex (#RRGGBB). Reserve "
                                                    "YELLOW_D for emphasis (per MANIM_SKILL §12)."
                                                ),
                                            },
                                            "persists_into_next_section": {
                                                "type": "boolean",
                                                "description": (
                                                    "If true, code-gen morphs this mobject into "
                                                    "the next section's content instead of "
                                                    "FadeOut. Use for visual-metaphor continuity."
                                                ),
                                            },
                                        },
                                    },
                                },
                                "caption": {
                                    "type": "string",
                                    "description": "On-screen text label for this section.",
                                },
                                "narration": {
                                    "type": "string",
                                    "description": "Spoken sentence(s) for this section. Plain English with math read aloud.",
                                },
                                "external_graphics": {
                                    "type": "array",
                                    "description": (
                                        "OPTIONAL, at most 3 items. Only populate when `enable_graphics=true` "
                                        "is signalled in the user instructions. Each entry "
                                        "is a request the runtime will fulfil BEFORE code-gen "
                                        "by generating a matplotlib chart, fetching a "
                                        "Wikimedia Commons stock image, or downloading an "
                                        "Iconify SVG. The vision LLM gates the result for "
                                        "relevance. The coder then receives local file paths "
                                        "and uses ImageMobject / SVGMobject (see MANIM_SKILL "
                                        "§6e). Empty array if no external graphics needed."
                                    ),
                                    "items": {
                                        "type": "object",
                                        "additionalProperties": False,
                                        "required": ["kind", "query", "alt_text"],
                                        "properties": {
                                            "kind": {
                                                "type": "string",
                                                "enum": ["chart", "stock_image", "icon"],
                                                "description": (
                                                    "chart = matplotlib (set `chart_spec`). "
                                                    "stock_image = Wikimedia Commons search "
                                                    "(set `query` to a short noun phrase). "
                                                    "icon = Iconify SVG (set `query` to "
                                                    "`set:name`, e.g. `heroicons:academic-cap`)."
                                                ),
                                            },
                                            "query": {
                                                "type": "string",
                                                "description": (
                                                    "Stock-image search term OR "
                                                    "Iconify `set:name`. Empty for charts."
                                                ),
                                            },
                                            "alt_text": {
                                                "type": "string",
                                                "description": (
                                                    "What this asset is meant to depict — "
                                                    "used by the vision relevance gate to "
                                                    "decide whether the fetched image is "
                                                    "actually appropriate."
                                                ),
                                            },
                                            "chart_spec": {
                                                "type": "object",
                                                "description": (
                                                    "Matplotlib chart spec — required when "
                                                    "kind=chart. Keys: type "
                                                    "(bar/line/pie/scatter/histogram), "
                                                    "data (depends on type), title, xlabel, "
                                                    "ylabel."
                                                ),
                                            },
                                        },
                                    },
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
