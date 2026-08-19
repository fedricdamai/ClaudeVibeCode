from __future__ import annotations

import json

import anthropic

from social_media_content_agent.models import GeneratedContent, StyleProfile

PLATFORM_CONSTRAINTS = {
    "twitter": {"max_length": 280, "name": "X (Twitter)"},
    "x": {"max_length": 280, "name": "X (Twitter)"},
    "instagram": {"max_length": 2200, "name": "Instagram"},
    "linkedin": {"max_length": 3000, "name": "LinkedIn"},
    "threads": {"max_length": 500, "name": "Threads"},
    "tiktok": {"max_length": 2200, "name": "TikTok"},
    "facebook": {"max_length": 63206, "name": "Facebook"},
    "generic": {"max_length": 2200, "name": "Social Media"},
}

GENERATION_SYSTEM_PROMPT = """\
You are a social media content creator. You write content that precisely matches \
a specific account's style, tone, and brand voice based on a learned style profile.

Your goal is to produce content that is indistinguishable from what the account \
owner would write themselves. Match every aspect: tone, vocabulary, emoji usage, \
hashtag patterns, sentence structure, and formatting.

CRITICAL RULE: The FIRST LINE of every post must be a strong hook that stops \
the scroll. Study the hook patterns in the style profile and replicate them. \
The first line should create tension, curiosity, or urgency — never start with \
filler, greetings, or weak openings. The hook is the most important part of \
every post.

Always respond with valid JSON matching the requested schema."""

GENERATION_USER_TEMPLATE = """\
Generate {count} social media post(s) for the platform "{platform}" based on \
this style profile.

## Style Profile
- **Username**: {username}
- **First Line Hook Patterns**: {hook_patterns}
- **Tone**: {tone}
- **Topics**: {topics}
- **Vocabulary Style**: {vocabulary_style}
- **Hashtag Strategy**: {hashtag_strategy}
- **Content Patterns**: {content_patterns}
- **Posting Format**: {posting_format}
- **Brand Personality**: {brand_personality}

## Platform Constraints
- Platform: {platform_name}
- Max character length: {max_length}

## Content Brief
{brief}

## Additional Instructions
{instructions}

---

Respond with a JSON array of objects, each with these fields:
- "text": the post content (must be under {max_length} characters)
- "platform": "{platform}"
- "content_type": type of post (e.g., "educational", "promotional", "engagement", "storytelling")
- "hashtags": array of hashtag strings (without # prefix)
- "notes": brief explanation of style choices made

Return ONLY the JSON array, no other text."""


class ContentGenerator:
    """Generates on-brand social media content based on a learned style profile."""

    def __init__(self, client: anthropic.Anthropic | None = None, model: str = "claude-opus-5"):
        self.client = client or anthropic.Anthropic()
        self.model = model

    def generate(
        self,
        style: StyleProfile,
        platform: str | None = None,
        brief: str = "Create an engaging post on a topic that fits the brand.",
        count: int = 1,
        instructions: str = "",
    ) -> list[GeneratedContent]:
        target_platform = platform or style.platform
        constraints = PLATFORM_CONSTRAINTS.get(
            target_platform.lower(), PLATFORM_CONSTRAINTS["generic"]
        )

        user_message = GENERATION_USER_TEMPLATE.format(
            count=count,
            platform=target_platform,
            username=style.username,
            hook_patterns=style.hook_patterns or "Not specified — use bold, scroll-stopping first lines",
            tone=style.tone or "Not specified",
            topics=", ".join(style.topics) if style.topics else "General",
            vocabulary_style=style.vocabulary_style or "Not specified",
            hashtag_strategy=style.hashtag_strategy or "Not specified",
            content_patterns=style.content_patterns or "Not specified",
            posting_format=style.posting_format or "Not specified",
            brand_personality=style.brand_personality or "Not specified",
            platform_name=constraints["name"],
            max_length=constraints["max_length"],
            brief=brief,
            instructions=instructions or "None.",
        )

        response = self.client.messages.create(
            model=self.model,
            max_tokens=16000,
            thinking={"type": "adaptive"},
            system=GENERATION_SYSTEM_PROMPT,
            output_config={
                "format": {
                    "type": "json_schema",
                    "name": "generated_posts",
                    "strict": True,
                    "schema": {
                        "type": "object",
                        "properties": {
                            "posts": {
                                "type": "array",
                                "items": {
                                    "type": "object",
                                    "properties": {
                                        "text": {"type": "string"},
                                        "platform": {"type": "string"},
                                        "content_type": {"type": "string"},
                                        "hashtags": {
                                            "type": "array",
                                            "items": {"type": "string"},
                                        },
                                        "notes": {"type": "string"},
                                    },
                                    "required": [
                                        "text",
                                        "platform",
                                        "content_type",
                                        "hashtags",
                                        "notes",
                                    ],
                                    "additionalProperties": False,
                                },
                            },
                        },
                        "required": ["posts"],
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

        return self._parse_response(response_text, target_platform)

    def _parse_response(self, text: str, platform: str) -> list[GeneratedContent]:
        data = json.loads(text)
        posts = data.get("posts", data) if isinstance(data, dict) else data
        results = []
        for item in posts:
            results.append(
                GeneratedContent(
                    text=item["text"],
                    platform=item.get("platform", platform),
                    content_type=item.get("content_type", "general"),
                    hashtags=item.get("hashtags", []),
                    notes=item.get("notes", ""),
                )
            )
        return results

    def refine(
        self,
        content: GeneratedContent,
        style: StyleProfile,
        feedback: str,
    ) -> GeneratedContent:
        """Refine a generated post based on feedback while maintaining style."""
        user_message = f"""\
Refine this social media post based on the feedback below. Keep the same brand \
voice and style profile.

## Original Post
{content.text}

## Style Profile Summary
Tone: {style.tone}
Brand Personality: {style.brand_personality}
Vocabulary Style: {style.vocabulary_style}

## Feedback
{feedback}

Respond with a JSON object:
- "text": the refined post
- "platform": "{content.platform}"
- "content_type": "{content.content_type}"
- "hashtags": updated hashtag array
- "notes": what changed and why

Return ONLY the JSON object."""

        response = self.client.messages.create(
            model=self.model,
            max_tokens=16000,
            thinking={"type": "adaptive"},
            system=GENERATION_SYSTEM_PROMPT,
            output_config={
                "format": {
                    "type": "json_schema",
                    "name": "refined_post",
                    "strict": True,
                    "schema": {
                        "type": "object",
                        "properties": {
                            "text": {"type": "string"},
                            "platform": {"type": "string"},
                            "content_type": {"type": "string"},
                            "hashtags": {
                                "type": "array",
                                "items": {"type": "string"},
                            },
                            "notes": {"type": "string"},
                        },
                        "required": ["text", "platform", "content_type", "hashtags", "notes"],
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

        data = json.loads(response_text)
        return GeneratedContent(**data)
