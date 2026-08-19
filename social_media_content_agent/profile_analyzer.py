from __future__ import annotations

import anthropic

from social_media_content_agent.models import ProfileData, StyleProfile

ANALYSIS_SYSTEM_PROMPT = """\
You are a social media content strategist and brand analyst. Your job is to \
deeply analyze a social media profile's content to extract a comprehensive \
style profile that can be used to generate new content matching the account's voice.

Analyze every dimension: tone, vocabulary, sentence structure, emoji usage, \
hashtag patterns, content themes, posting format, call-to-action style, \
engagement patterns, and brand personality.

PAY SPECIAL ATTENTION TO FIRST-LINE HOOKS. The opening line of every post is \
the single most important element for engagement. Analyze exactly how this \
account opens its posts: do they lead with a bold claim, a question, a \
surprising stat, a contrast, a declarative statement? What makes their hooks \
stop the scroll? Extract the exact hook patterns and formulas used.

Be specific and actionable — vague observations like "professional tone" are \
not useful. Instead describe exactly HOW the tone manifests: sentence length, \
word choice, punctuation patterns, formality level, humor style, etc."""

ANALYSIS_USER_TEMPLATE = """\
Analyze this social media profile and extract a detailed style profile.

## Profile Info
- Username: {username}
- Platform: {platform}
- Bio: {bio}
- Niche: {niche}
- Brand voice (self-described): {brand_voice}
- Target audience: {target_audience}
- Follower count: {follower_count}

## Sample Posts ({post_count} total)
{posts_text}

---

Provide your analysis in the following structured sections. Be extremely specific \
and include concrete examples from the posts above:

1. **FIRST LINE HOOKS**: This is the MOST IMPORTANT section. Analyze how the \
account opens every single post. Quote the exact first lines. Categorize the \
hook types used (bold claim, rhetorical question, surprising statistic, \
contrast/tension, declarative news, historical framing, etc.). Describe the \
formula: how many words, what emotional trigger, what makes it stop the scroll. \
Provide 5-8 example first lines and label each hook type.

2. **TONE**: Describe the exact tone — formality level, emotional register, \
energy level. Quote specific phrases that exemplify the tone.

3. **TOPICS**: List the recurring themes and subject areas, ranked by frequency.

4. **VOCABULARY STYLE**: Describe word choice patterns — technical vs casual, \
jargon, slang, abbreviations, emoji usage patterns, punctuation habits.

5. **HASHTAG STRATEGY**: How are hashtags used? How many per post? Branded vs \
generic? Placement patterns?

6. **CONTENT PATTERNS**: Describe structural patterns — post length, use of \
lists/bullets, questions, calls-to-action, storytelling techniques.

7. **POSTING FORMAT**: How is content formatted? Line breaks, spacing, emoji \
placement, thread structure.

8. **ENGAGEMENT INSIGHTS**: What types of content drive the most engagement \
based on the data? What patterns correlate with higher engagement?

9. **BRAND PERSONALITY**: Summarize the overall brand personality in 3-5 \
adjectives and describe the persona as if it were a person."""


class ProfileAnalyzer:
    """Analyzes social media profiles to extract a style profile using Claude."""

    def __init__(self, client: anthropic.Anthropic | None = None, model: str = "claude-opus-5"):
        self.client = client or anthropic.Anthropic()
        self.model = model

    def analyze(self, profile: ProfileData) -> StyleProfile:
        posts_text = self._format_posts(profile.posts)

        user_message = ANALYSIS_USER_TEMPLATE.format(
            username=profile.username,
            platform=profile.platform,
            bio=profile.bio or "(not provided)",
            niche=profile.niche or "(not provided)",
            brand_voice=profile.brand_voice or "(not provided)",
            target_audience=profile.target_audience or "(not provided)",
            follower_count=profile.follower_count or "unknown",
            post_count=len(profile.posts),
            posts_text=posts_text,
        )

        response = self.client.messages.create(
            model=self.model,
            max_tokens=16000,
            thinking={"type": "adaptive"},
            system=ANALYSIS_SYSTEM_PROMPT,
            messages=[{"role": "user", "content": user_message}],
        )

        analysis_text = ""
        for block in response.content:
            if block.type == "text":
                analysis_text += block.text

        return self._parse_analysis(profile, analysis_text)

    def _format_posts(self, posts: list) -> str:
        if not posts:
            return "(no posts provided)"
        lines = []
        for i, post in enumerate(posts, 1):
            engagement_str = ""
            if post.engagement:
                parts = [f"{k}: {v}" for k, v in post.engagement.items()]
                engagement_str = f" | Engagement: {', '.join(parts)}"
            hashtags_str = ""
            if post.hashtags:
                hashtags_str = f" | Hashtags: {' '.join(post.hashtags)}"
            lines.append(
                f"### Post {i}{engagement_str}{hashtags_str}\n{post.text}\n"
            )
        return "\n".join(lines)

    def _parse_analysis(self, profile: ProfileData, analysis: str) -> StyleProfile:
        sections = {
            "hook_patterns": "",
            "tone": "",
            "topics": [],
            "vocabulary_style": "",
            "hashtag_strategy": "",
            "content_patterns": "",
            "posting_format": "",
            "engagement_insights": "",
            "brand_personality": "",
        }

        current_section = None
        current_lines: list[str] = []
        section_map = {
            "first line hook": "hook_patterns",
            "first-line hook": "hook_patterns",
            "hook pattern": "hook_patterns",
            "hook": "hook_patterns",
            "tone": "tone",
            "topics": "topics",
            "vocabulary style": "vocabulary_style",
            "vocabulary": "vocabulary_style",
            "hashtag strategy": "hashtag_strategy",
            "hashtag": "hashtag_strategy",
            "content patterns": "content_patterns",
            "content pattern": "content_patterns",
            "posting format": "posting_format",
            "format": "posting_format",
            "engagement insights": "engagement_insights",
            "engagement": "engagement_insights",
            "brand personality": "brand_personality",
            "personality": "brand_personality",
        }

        for line in analysis.split("\n"):
            stripped = line.strip().lower()
            matched = False
            for keyword, section_key in section_map.items():
                if keyword in stripped and (stripped.startswith("#") or stripped.startswith("**")):
                    if current_section and current_lines:
                        content = "\n".join(current_lines).strip()
                        if current_section == "topics":
                            sections["topics"] = [
                                t.strip().lstrip("-•*123456789. ")
                                for t in content.split("\n")
                                if t.strip() and t.strip().lstrip("-•*123456789. ")
                            ]
                        else:
                            sections[current_section] = content
                    current_section = section_key
                    current_lines = []
                    matched = True
                    break
            if not matched:
                current_lines.append(line)

        if current_section and current_lines:
            content = "\n".join(current_lines).strip()
            if current_section == "topics":
                sections["topics"] = [
                    t.strip().lstrip("-•*123456789. ")
                    for t in content.split("\n")
                    if t.strip() and t.strip().lstrip("-•*123456789. ")
                ]
            else:
                sections[current_section] = content

        return StyleProfile(
            username=profile.username,
            platform=profile.platform,
            raw_analysis=analysis,
            **sections,
        )
