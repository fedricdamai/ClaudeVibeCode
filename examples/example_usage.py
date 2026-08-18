"""
Example: Using the Social Media Content Agent programmatically.

Prerequisites:
    pip install -e .
    export ANTHROPIC_API_KEY=your-key-here
"""

from social_media_content_agent import ContentAgent

agent = ContentAgent(storage_dir="profiles")

# --- Step 1: Ingest a profile ---
profile = agent.ingest_profile("examples/sample_profile.json")
print(f"Ingested @{profile.username} with {len(profile.posts)} posts\n")

# --- Step 2: Train (analyze the profile to learn its style) ---
print("Training on profile... (this calls the Claude API)")
style = agent.train(profile.username, profile.platform)

print(f"Learned style for @{style.username}:")
print(f"  Tone: {style.tone[:100]}...")
print(f"  Topics: {', '.join(style.topics[:5])}")
print(f"  Brand Personality: {style.brand_personality[:100]}...")

# --- Step 3: Generate content ---
print("\nGenerating content...")
posts = agent.generate(
    username=profile.username,
    platform=profile.platform,
    brief="Write a post about the importance of writing tests in software development",
    count=2,
)

for i, post in enumerate(posts, 1):
    print(f"\n--- Generated Post {i} ({post.content_type}) ---")
    print(post.text)
    if post.hashtags:
        print(f"Hashtags: {' '.join('#' + h for h in post.hashtags)}")

# --- Step 4: Refine based on feedback ---
if posts:
    print("\nRefining first post with feedback...")
    refined = agent.refine(
        content=posts[0],
        username=profile.username,
        platform=profile.platform,
        feedback="Make it shorter and punchier. Add a stronger hook at the beginning.",
    )
    print(f"\n--- Refined Post ---")
    print(refined.text)

# --- Step 5: Cross-platform generation ---
print("\nGenerating LinkedIn version...")
linkedin_posts = agent.generate(
    username=profile.username,
    platform=profile.platform,
    target_platform="linkedin",
    brief="Write a thought leadership post about engineering culture",
    count=1,
)
for post in linkedin_posts:
    print(f"\n--- LinkedIn Post ({post.content_type}) ---")
    print(post.text)

# --- Or ingest directly from a dict ---
custom_profile = agent.ingest_profile({
    "username": "designguru",
    "platform": "instagram",
    "bio": "UI/UX designer | Making digital experiences delightful",
    "niche": "design",
    "brand_voice": "Inspiring, visual-first, emoji-friendly",
    "target_audience": "Designers, product managers, creatives",
    "posts": [
        {
            "text": "Design is not just what it looks like. Design is how it works. Every pixel tells a story.",
            "platform": "instagram",
            "engagement": {"likes": 520, "comments": 34},
            "hashtags": ["uidesign", "uxdesign", "designthinking"],
        },
        {
            "text": "Your users don't care about your design system. They care about getting things done. Build for outcomes, not aesthetics.",
            "platform": "instagram",
            "engagement": {"likes": 380, "comments": 28},
            "hashtags": ["productdesign", "userexperience"],
        },
    ],
})
print(f"\nIngested @{custom_profile.username} on {custom_profile.platform}")
