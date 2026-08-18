# Social Media Content Agent

An AI agent that learns from social media account profiles and generates on-brand content. Powered by the Claude API.

## How It Works

1. **Ingest** — Feed the agent your social media profile data (posts, bio, brand info)
2. **Train** — The agent analyzes your content to extract a detailed style profile (tone, vocabulary, patterns, hashtag strategy, brand personality)
3. **Generate** — Create new content that matches your learned style for any platform
4. **Refine** — Iterate on generated content with feedback while maintaining brand voice

## Setup

```bash
pip install -e .
export ANTHROPIC_API_KEY=your-key-here
```

## CLI Usage

```bash
# Ingest a profile from JSON
smca ingest --profile-json examples/sample_profile.json

# Or ingest from a posts file
smca ingest --posts-file my_posts.txt --username myaccount --platform twitter \
  --bio "My bio" --niche "tech" --brand-voice "casual and insightful"

# Train on the profile (analyzes style)
smca train myaccount --platform twitter

# View the learned style
smca show-style myaccount --platform twitter

# Generate content
smca generate myaccount --platform twitter \
  --brief "Write about the importance of testing" --count 3

# Generate for a different platform
smca generate myaccount --platform twitter --target-platform linkedin \
  --brief "Thought leadership on engineering culture"

# Save output to JSON
smca generate myaccount --count 5 -o generated_posts.json

# List all profiles
smca list
```

## Python API

```python
from social_media_content_agent import ContentAgent

agent = ContentAgent()

# Ingest
profile = agent.ingest_profile("examples/sample_profile.json")

# Train
style = agent.train(profile.username, profile.platform)

# Generate
posts = agent.generate(
    username=profile.username,
    platform=profile.platform,
    brief="Write about code reviews",
    count=3,
)

# Refine
refined = agent.refine(
    content=posts[0],
    username=profile.username,
    platform=profile.platform,
    feedback="Make it shorter and add a hook",
)
```

## Profile Data Format

```json
{
  "username": "myaccount",
  "platform": "twitter",
  "bio": "Your account bio",
  "niche": "tech/design/marketing/etc",
  "brand_voice": "How you'd describe your voice",
  "target_audience": "Who you're writing for",
  "follower_count": 5000,
  "posts": [
    {
      "text": "Your post content here",
      "platform": "twitter",
      "engagement": {"likes": 100, "retweets": 20},
      "hashtags": ["tag1", "tag2"]
    }
  ]
}
```

## Supported Platforms

Twitter/X, Instagram, LinkedIn, Threads, TikTok, Facebook — each with platform-specific character limits and formatting guidance.

## Architecture

- `agent.py` — High-level orchestrator (ingest, train, generate, refine)
- `profile_analyzer.py` — Style extraction via Claude API analysis
- `content_generator.py` — Content generation with structured outputs
- `profile_store.py` — JSON-based persistence for profiles and style data
- `models.py` — Pydantic data models
- `cli.py` — Command-line interface
