---
name: adi-content
description: Generate ADI Chain ecosystem social media content with iterative multi-pass quality refinement. Automatically scores, reviews, and improves drafts until they match each account's exact brand voice.
---

# ADI Chain Content Generation Skill

When the user asks for social media copy, posts, threads, or content for any ADI Chain ecosystem account (@ADIChain_, @ADI_Foundation, @AndreyLazorenko, @Plasma), use the iterative content generation pipeline in this repository.

## How It Works

The pipeline generates a draft, then runs it through multiple scoring and refinement passes until the quality converges. Each pass:

1. **Scores** the draft against the trained style profile (hook quality, tone, vocabulary, structure, personality — each scored 1-10)
2. **Identifies** specific weaknesses with actionable feedback
3. **Rewrites** the draft to fix every identified issue
4. **Re-scores** the improved version

The loop continues until:
- The draft scores 8+/10 overall AND 8+/10 on the first-line hook (PASS), or
- The score stops improving (convergence), or
- Max iterations reached (default: 5 passes)

## First-Line Hooks (HIGHEST PRIORITY)

The opening line of every post is the single most important quality signal. If the hook is weak, generic, or doesn't match the account's hook patterns, the post CANNOT pass quality review no matter how good the rest is.

## Account Style Profiles

Each account has a trained style profile stored in the `profiles/` directory. The profiles were learned from real posts and capture:

- **@ADIChain_**: Authoritative, institutional-grade, data-driven. Opens with bold reframing claims, provocative questions, or milestone statements. Uses institutional finance language. No crypto slang, no emojis in body text, no hype.
- **@ADI_Foundation**: Educational, ecosystem-focused. Thread-heavy format explaining complex concepts.
- **@AndreyLazorenko**: Personal founder voice. Team announcements, investment milestones, partnership commentary.
- **@Plasma**: Product-focused, feature announcements. Direct, user-benefit-oriented.

## Usage

Run the agent programmatically:

```python
from social_media_content_agent import ContentAgent

agent = ContentAgent(storage_dir="profiles")

# Generate with iterative refinement (default: up to 5 passes)
posts = agent.generate_iterative(
    username="ADIChain_",
    platform="twitter",
    brief="Write a post about the new cross-border settlement partnership",
    count=1,
)

for post in posts:
    print(post.text)
    print(post.notes)  # Shows refinement history
```

Or via CLI:

```bash
smca generate ADIChain_ --brief "Post about cross-border settlement" --max-iterations 5
```

## When to Use This Skill

Activate whenever the user requests content for:
- ADI Chain / @ADIChain_
- ADI Foundation / @ADI_Foundation
- Andrey Lazorenko / @AndreyLazorenko
- Plasma / @Plasma
- Any "ADI" ecosystem account

Always use `generate_iterative` (multi-pass) rather than `generate` (single-pass) to ensure maximum quality.
