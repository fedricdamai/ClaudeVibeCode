from __future__ import annotations

import json
from pathlib import Path

import anthropic

from social_media_content_agent.chat import StyleAwareChat
from social_media_content_agent.content_generator import ContentGenerator
from social_media_content_agent.iterative_refiner import IterativeRefiner
from social_media_content_agent.models import (
    GeneratedContent,
    PostData,
    ProfileData,
    StyleProfile,
)
from social_media_content_agent.profile_analyzer import ProfileAnalyzer
from social_media_content_agent.profile_store import ProfileStore


class ContentAgent:
    """High-level agent that learns from social media profiles and generates content.

    Workflow:
        1. Ingest profile data (from JSON file, dict, or manual construction)
        2. Train (analyze) the profile to extract a style profile
        3. Generate content matching the learned style
        4. Refine content based on feedback
    """

    def __init__(
        self,
        api_key: str | None = None,
        model: str = "claude-opus-5",
        storage_dir: str | Path = "profiles",
    ):
        self.client = anthropic.Anthropic(api_key=api_key) if api_key else anthropic.Anthropic()
        self.model = model
        self.store = ProfileStore(storage_dir)
        self.analyzer = ProfileAnalyzer(client=self.client, model=model)
        self.generator = ContentGenerator(client=self.client, model=model)
        self.refiner = IterativeRefiner(client=self.client, model=model)

    def ingest_profile(self, source: str | Path | dict) -> ProfileData:
        """Load profile data from a JSON file path or a dict."""
        if isinstance(source, dict):
            profile = ProfileData.model_validate(source)
        else:
            path = Path(source)
            if not path.exists():
                raise FileNotFoundError(f"Profile file not found: {path}")
            raw = json.loads(path.read_text())
            profile = ProfileData.model_validate(raw)

        self.store.save_profile(profile)
        return profile

    def ingest_posts_from_file(
        self,
        username: str,
        platform: str,
        posts_file: str | Path,
        bio: str = "",
        niche: str = "",
        brand_voice: str = "",
        target_audience: str = "",
    ) -> ProfileData:
        """Create a profile from a file containing one post per line or a JSON array of posts."""
        path = Path(posts_file)
        text = path.read_text()

        try:
            raw_posts = json.loads(text)
            if isinstance(raw_posts, list):
                posts = []
                for item in raw_posts:
                    if isinstance(item, str):
                        posts.append(PostData(text=item, platform=platform))
                    elif isinstance(item, dict):
                        item.setdefault("platform", platform)
                        posts.append(PostData.model_validate(item))
                    else:
                        posts.append(PostData(text=str(item), platform=platform))
            else:
                raise ValueError("Expected a JSON array")
        except (json.JSONDecodeError, ValueError):
            posts = [
                PostData(text=line.strip(), platform=platform)
                for line in text.strip().split("\n")
                if line.strip()
            ]

        profile = ProfileData(
            username=username,
            platform=platform,
            bio=bio,
            niche=niche,
            brand_voice=brand_voice,
            target_audience=target_audience,
            posts=posts,
        )
        self.store.save_profile(profile)
        return profile

    def train(self, username: str, platform: str) -> StyleProfile:
        """Analyze a stored profile to learn its content style."""
        profile = self.store.load_profile(username, platform)
        if profile is None:
            raise ValueError(
                f"No profile found for @{username} on {platform}. "
                "Ingest a profile first with ingest_profile() or ingest_posts_from_file()."
            )
        if not profile.posts:
            raise ValueError(
                f"Profile @{username} has no posts to analyze. "
                "Add posts to the profile data and re-ingest."
            )

        style = self.analyzer.analyze(profile)
        self.store.save_style(style)
        return style

    def generate(
        self,
        username: str,
        platform: str,
        brief: str = "Create an engaging post on a topic that fits the brand.",
        count: int = 1,
        target_platform: str | None = None,
        instructions: str = "",
    ) -> list[GeneratedContent]:
        """Generate content matching a trained profile's style."""
        style = self.store.load_style(username, platform)
        if style is None:
            raise ValueError(
                f"No style profile found for @{username} on {platform}. "
                "Train the profile first with train()."
            )

        return self.generator.generate(
            style=style,
            platform=target_platform,
            brief=brief,
            count=count,
            instructions=instructions,
        )

    def generate_iterative(
        self,
        username: str,
        platform: str,
        brief: str = "Create an engaging post on a topic that fits the brand.",
        count: int = 1,
        target_platform: str | None = None,
        instructions: str = "",
        max_iterations: int = 5,
        target_score: int = 8,
        on_iteration: callable | None = None,
    ) -> list[GeneratedContent]:
        """Generate content with iterative multi-pass refinement.

        Each draft is scored against the style profile, then refined and
        re-scored in a loop until it passes quality gates or stops improving.
        """
        style = self.store.load_style(username, platform)
        if style is None:
            raise ValueError(
                f"No style profile found for @{username} on {platform}. "
                "Train the profile first with train()."
            )

        self.refiner.max_iterations = max_iterations
        self.refiner.target_score = target_score

        drafts = self.generator.generate(
            style=style,
            platform=target_platform,
            brief=brief,
            count=count,
            instructions=instructions,
        )

        refined = []
        for draft in drafts:
            best, _history = self.refiner.refine_until_converged(
                draft=draft,
                style=style,
                on_iteration=on_iteration,
            )
            refined.append(best)

        return refined

    def refine(
        self,
        content: GeneratedContent,
        username: str,
        platform: str,
        feedback: str,
    ) -> GeneratedContent:
        """Refine generated content based on feedback."""
        style = self.store.load_style(username, platform)
        if style is None:
            raise ValueError(f"No style profile found for @{username} on {platform}.")
        return self.generator.refine(content, style, feedback)

    def list_profiles(self) -> list[tuple[str, str]]:
        return self.store.list_profiles()

    def list_trained(self) -> list[tuple[str, str]]:
        return self.store.list_trained()

    def get_style(self, username: str, platform: str) -> StyleProfile | None:
        return self.store.load_style(username, platform)

    def start_chat(
        self,
        username: str,
        platform: str,
        review_enabled: bool = True,
    ) -> StyleAwareChat:
        """Start an interactive chat session with the style profile loaded.

        Every response passes through a style review gate before reaching the user.
        Set review_enabled=False to skip the review pass (faster, single-pass only).
        """
        style = self.store.load_style(username, platform)
        if style is None:
            raise ValueError(
                f"No style profile found for @{username} on {platform}. "
                "Train the profile first with train()."
            )
        return StyleAwareChat(
            style=style,
            client=self.client,
            model=self.model,
            review_enabled=review_enabled,
        )
