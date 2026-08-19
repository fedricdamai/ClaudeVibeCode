from __future__ import annotations

import json

import anthropic

from social_media_content_agent.models import GeneratedContent, StyleProfile

SCORER_SYSTEM_PROMPT = """\
You are a ruthless brand voice quality scorer. You evaluate social media drafts \
against a style profile and return a structured JSON score.

You are HARSH. Most drafts score 5-7 out of 10. A 9+ means the post is \
indistinguishable from the account owner's actual writing. A 10 is virtually \
never awarded.

FIRST LINE HOOK is the single most important criterion — it is worth as much \
as all other criteria combined. If the first line is weak, generic, or doesn't \
match the account's hook patterns, the post CANNOT score above 6 no matter \
how good the rest is."""

SCORER_USER_TEMPLATE = """\
Score this draft against the style profile.

## Style Profile for @{username}
- **First Line Hook Patterns**: {hook_patterns}
- **Tone**: {tone}
- **Vocabulary Style**: {vocabulary_style}
- **Content Patterns**: {content_patterns}
- **Posting Format**: {posting_format}
- **Brand Personality**: {brand_personality}
- **Hashtag Strategy**: {hashtag_strategy}

## Draft to Score
{draft}

---

Score each dimension 1-10 and provide specific, actionable feedback for \
anything below 8. Be concrete — quote the exact words that fail and suggest \
exact replacements.

Return JSON with this structure:
{{
  "hook_score": <1-10>,
  "hook_feedback": "<specific feedback on the first line>",
  "tone_score": <1-10>,
  "tone_feedback": "<specific feedback>",
  "vocabulary_score": <1-10>,
  "vocabulary_feedback": "<specific feedback>",
  "structure_score": <1-10>,
  "structure_feedback": "<specific feedback>",
  "personality_score": <1-10>,
  "personality_feedback": "<specific feedback>",
  "overall_score": <1-10>,
  "verdict": "PASS" or "NEEDS_WORK",
  "top_issues": ["issue 1", "issue 2", ...]
}}

A verdict of "PASS" requires overall_score >= 8 AND hook_score >= 8. \
Otherwise verdict must be "NEEDS_WORK".

Return ONLY the JSON object."""

REFINE_SYSTEM_PROMPT = """\
You are a social media content editor. You receive a draft post, its style \
profile, and specific quality feedback. Your job is to rewrite the post to \
fix every issue identified while preserving the core message.

CRITICAL: The FIRST LINE HOOK is the most important element. If the feedback \
identifies a weak hook, that is your #1 priority to fix. Study the hook \
patterns in the style profile and match them exactly.

Return ONLY the improved post text — no commentary, no explanations, no \
"here's the revised version". Just the post."""

REFINE_USER_TEMPLATE = """\
Improve this draft based on the feedback below.

## Style Profile for @{username}
- **First Line Hook Patterns**: {hook_patterns}
- **Tone**: {tone}
- **Vocabulary Style**: {vocabulary_style}
- **Content Patterns**: {content_patterns}
- **Posting Format**: {posting_format}
- **Brand Personality**: {brand_personality}
- **Hashtag Strategy**: {hashtag_strategy}

## Current Draft (Iteration {iteration})
{draft}

## Quality Score
Overall: {overall_score}/10 | Hook: {hook_score}/10

## Issues to Fix (in priority order)
{issues}

## Specific Feedback
- Hook: {hook_feedback}
- Tone: {tone_feedback}
- Vocabulary: {vocabulary_feedback}
- Structure: {structure_feedback}
- Personality: {personality_feedback}

---

Rewrite the post fixing ALL issues above. The first line hook is your #1 \
priority. Output ONLY the improved post text."""


class IterationResult:
    __slots__ = ("text", "scores", "iteration")

    def __init__(self, text: str, scores: dict, iteration: int):
        self.text = text
        self.scores = scores
        self.iteration = iteration


class IterativeRefiner:
    """Multi-pass refinement engine that loops until quality converges."""

    def __init__(
        self,
        client: anthropic.Anthropic | None = None,
        model: str = "claude-opus-5",
        max_iterations: int = 5,
        target_score: int = 8,
        min_improvement: float = 0.3,
    ):
        self.client = client or anthropic.Anthropic()
        self.model = model
        self.max_iterations = max_iterations
        self.target_score = target_score
        self.min_improvement = min_improvement

    def refine_until_converged(
        self,
        draft: GeneratedContent,
        style: StyleProfile,
        on_iteration: callable | None = None,
    ) -> tuple[GeneratedContent, list[IterationResult]]:
        """Run iterative refinement until the draft passes or stops improving.

        Returns the best version and the full iteration history.
        """
        history: list[IterationResult] = []
        current_text = draft.text
        best_text = current_text
        best_score = 0.0

        for i in range(1, self.max_iterations + 1):
            scores = self._score(current_text, style)
            overall = scores.get("overall_score", 0)
            hook = scores.get("hook_score", 0)
            verdict = scores.get("verdict", "NEEDS_WORK")

            result = IterationResult(text=current_text, scores=scores, iteration=i)
            history.append(result)

            if on_iteration:
                on_iteration(result)

            if overall > best_score:
                best_score = overall
                best_text = current_text

            if verdict == "PASS" and overall >= self.target_score and hook >= self.target_score:
                break

            if i > 1:
                prev_score = history[-2].scores.get("overall_score", 0)
                if overall - prev_score < self.min_improvement and overall >= 7:
                    break

            if i < self.max_iterations:
                current_text = self._refine(current_text, style, scores, i)

        return (
            GeneratedContent(
                text=best_text,
                platform=draft.platform,
                content_type=draft.content_type,
                hashtags=draft.hashtags,
                notes=self._build_refinement_notes(history),
            ),
            history,
        )

    def _score(self, text: str, style: StyleProfile) -> dict:
        user_message = SCORER_USER_TEMPLATE.format(
            username=style.username,
            hook_patterns=style.hook_patterns or "Not specified",
            tone=style.tone or "Not specified",
            vocabulary_style=style.vocabulary_style or "Not specified",
            content_patterns=style.content_patterns or "Not specified",
            posting_format=style.posting_format or "Not specified",
            brand_personality=style.brand_personality or "Not specified",
            hashtag_strategy=style.hashtag_strategy or "Not specified",
            draft=text,
        )

        response = self.client.messages.create(
            model=self.model,
            max_tokens=4096,
            thinking={"type": "adaptive"},
            system=SCORER_SYSTEM_PROMPT,
            output_config={
                "format": {
                    "type": "json_schema",
                    "name": "quality_score",
                    "strict": True,
                    "schema": {
                        "type": "object",
                        "properties": {
                            "hook_score": {"type": "integer"},
                            "hook_feedback": {"type": "string"},
                            "tone_score": {"type": "integer"},
                            "tone_feedback": {"type": "string"},
                            "vocabulary_score": {"type": "integer"},
                            "vocabulary_feedback": {"type": "string"},
                            "structure_score": {"type": "integer"},
                            "structure_feedback": {"type": "string"},
                            "personality_score": {"type": "integer"},
                            "personality_feedback": {"type": "string"},
                            "overall_score": {"type": "integer"},
                            "verdict": {"type": "string"},
                            "top_issues": {
                                "type": "array",
                                "items": {"type": "string"},
                            },
                        },
                        "required": [
                            "hook_score", "hook_feedback",
                            "tone_score", "tone_feedback",
                            "vocabulary_score", "vocabulary_feedback",
                            "structure_score", "structure_feedback",
                            "personality_score", "personality_feedback",
                            "overall_score", "verdict", "top_issues",
                        ],
                        "additionalProperties": False,
                    },
                }
            },
            messages=[{"role": "user", "content": user_message}],
        )

        response_text = ""
        for block in response.content:
            if block.type == "text":
                response_text += block.text

        return json.loads(response_text)

    def _refine(self, text: str, style: StyleProfile, scores: dict, iteration: int) -> str:
        issues = "\n".join(
            f"- {issue}" for issue in scores.get("top_issues", ["Improve overall quality"])
        )

        user_message = REFINE_USER_TEMPLATE.format(
            username=style.username,
            hook_patterns=style.hook_patterns or "Not specified",
            tone=style.tone or "Not specified",
            vocabulary_style=style.vocabulary_style or "Not specified",
            content_patterns=style.content_patterns or "Not specified",
            posting_format=style.posting_format or "Not specified",
            brand_personality=style.brand_personality or "Not specified",
            hashtag_strategy=style.hashtag_strategy or "Not specified",
            draft=text,
            iteration=iteration,
            overall_score=scores.get("overall_score", "?"),
            hook_score=scores.get("hook_score", "?"),
            issues=issues,
            hook_feedback=scores.get("hook_feedback", "Not assessed"),
            tone_feedback=scores.get("tone_feedback", "Not assessed"),
            vocabulary_feedback=scores.get("vocabulary_feedback", "Not assessed"),
            structure_feedback=scores.get("structure_feedback", "Not assessed"),
            personality_feedback=scores.get("personality_feedback", "Not assessed"),
        )

        response = self.client.messages.create(
            model=self.model,
            max_tokens=8000,
            thinking={"type": "adaptive"},
            system=REFINE_SYSTEM_PROMPT,
            messages=[{"role": "user", "content": user_message}],
        )

        return "".join(block.text for block in response.content if block.type == "text")

    def _build_refinement_notes(self, history: list[IterationResult]) -> str:
        lines = [f"Iterative refinement: {len(history)} passes"]
        for r in history:
            s = r.scores
            verdict = s.get("verdict", "?")
            lines.append(
                f"  Pass {r.iteration}: overall={s.get('overall_score','?')}/10 "
                f"hook={s.get('hook_score','?')}/10 [{verdict}]"
            )
        final = history[-1].scores
        if final.get("verdict") == "PASS":
            lines.append("  Result: CONVERGED — passed quality gate")
        else:
            lines.append(f"  Result: Best achievable — score {final.get('overall_score','?')}/10")
        return "\n".join(lines)
