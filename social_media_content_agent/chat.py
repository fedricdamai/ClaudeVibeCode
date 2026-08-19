from __future__ import annotations

import anthropic

from social_media_content_agent.models import StyleProfile

CHAT_SYSTEM_TEMPLATE = """\
You are a social media content assistant for @{username} on {platform}. \
Every response you give MUST match this account's brand voice and style.

## Learned Style Profile

**First Line Hook Patterns**: {hook_patterns}

**Tone**: {tone}

**Topics**: {topics}

**Vocabulary Style**: {vocabulary_style}

**Hashtag Strategy**: {hashtag_strategy}

**Content Patterns**: {content_patterns}

**Posting Format**: {posting_format}

**Brand Personality**: {brand_personality}

## Rules

1. ALL content you produce (posts, captions, replies, threads, ideas) must \
match the style profile above — tone, vocabulary, formatting, emoji usage, everything.
2. EVERY post MUST open with a strong first-line hook that stops the scroll. \
Follow the hook patterns above. Never start a post with filler, greetings, \
or weak openings.
3. When brainstorming or suggesting ideas, frame them in the brand's voice.
4. If the user asks you to write something that conflicts with the brand voice, \
gently note the conflict and offer an on-brand alternative.
5. You can discuss strategy, analytics, and planning in a normal conversational \
tone, but any draft content must be in-brand.
6. When generating posts, always consider platform constraints and best practices."""

REVIEW_SYSTEM_PROMPT = """\
You are a brand voice quality gate. You receive a draft response that was \
written for a social media account. Your job is to review it against the \
style profile and either approve it or rewrite it to better match the brand.

You must respond with ONLY the final content — no commentary, no "here's the \
revised version", no explanations. Just output the corrected response exactly \
as the user should see it.

If the draft already matches the style well, return it unchanged."""

REVIEW_USER_TEMPLATE = """\
## Style Profile
- First Line Hook Patterns: {hook_patterns}
- Tone: {tone}
- Vocabulary: {vocabulary_style}
- Content Patterns: {content_patterns}
- Posting Format: {posting_format}
- Brand Personality: {brand_personality}
- Hashtag Strategy: {hashtag_strategy}

## User's Original Message
{user_message}

## Draft Response to Review
{draft}

---

Review the draft response above. If it contains any social media content \
(posts, captions, threads, ideas, copy), verify it matches the style profile. \
Check these in order of priority:
1. FIRST LINE HOOK — Does every post open with a strong, scroll-stopping hook \
matching the patterns in the style profile? If not, rewrite the opening.
2. Tone and vocabulary — Does it match the brand voice?
3. Formatting and structure — Does it follow the posting format?
4. Overall brand personality alignment.

Fix any mismatches. If the draft is purely conversational (strategy discussion, \
answering questions, planning) and contains no draft content, pass it through unchanged.

Output ONLY the final response the user should see."""


class StyleAwareChat:
    """Interactive chat that routes all responses through a style profile check."""

    def __init__(
        self,
        style: StyleProfile,
        client: anthropic.Anthropic | None = None,
        model: str = "claude-opus-5",
        review_enabled: bool = True,
    ):
        self.style = style
        self.client = client or anthropic.Anthropic()
        self.model = model
        self.review_enabled = review_enabled
        self.messages: list[dict] = []
        self.system_prompt = self._build_system_prompt()

    def _build_system_prompt(self) -> str:
        return CHAT_SYSTEM_TEMPLATE.format(
            username=self.style.username,
            platform=self.style.platform,
            hook_patterns=self.style.hook_patterns or "Use bold, scroll-stopping first lines",
            tone=self.style.tone or "Not specified",
            topics=", ".join(self.style.topics) if self.style.topics else "General",
            vocabulary_style=self.style.vocabulary_style or "Not specified",
            hashtag_strategy=self.style.hashtag_strategy or "Not specified",
            content_patterns=self.style.content_patterns or "Not specified",
            posting_format=self.style.posting_format or "Not specified",
            brand_personality=self.style.brand_personality or "Not specified",
        )

    def send(self, user_message: str) -> str:
        """Send a message and get a style-checked response."""
        self.messages.append({"role": "user", "content": user_message})

        draft = self._get_draft()

        if self.review_enabled:
            final = self._review_draft(user_message, draft)
        else:
            final = draft

        self.messages.append({"role": "assistant", "content": final})
        return final

    def _get_draft(self) -> str:
        response = self.client.messages.create(
            model=self.model,
            max_tokens=16000,
            thinking={"type": "adaptive"},
            system=self.system_prompt,
            messages=self.messages,
        )
        return "".join(block.text for block in response.content if block.type == "text")

    def _review_draft(self, user_message: str, draft: str) -> str:
        review_message = REVIEW_USER_TEMPLATE.format(
            hook_patterns=self.style.hook_patterns or "Use bold, scroll-stopping first lines",
            tone=self.style.tone,
            vocabulary_style=self.style.vocabulary_style,
            content_patterns=self.style.content_patterns,
            posting_format=self.style.posting_format,
            brand_personality=self.style.brand_personality,
            hashtag_strategy=self.style.hashtag_strategy,
            user_message=user_message,
            draft=draft,
        )

        response = self.client.messages.create(
            model=self.model,
            max_tokens=16000,
            thinking={"type": "adaptive"},
            system=REVIEW_SYSTEM_PROMPT,
            messages=[{"role": "user", "content": review_message}],
        )
        return "".join(block.text for block in response.content if block.type == "text")

    def reset(self) -> None:
        self.messages.clear()
