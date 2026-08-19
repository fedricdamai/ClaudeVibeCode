from __future__ import annotations

from pydantic import BaseModel, Field


class PostData(BaseModel):
    text: str
    platform: str = "generic"
    engagement: dict[str, int] = Field(default_factory=dict)
    hashtags: list[str] = Field(default_factory=list)
    media_type: str | None = None
    posted_at: str | None = None


class ProfileData(BaseModel):
    username: str
    platform: str = "generic"
    bio: str = ""
    posts: list[PostData] = Field(default_factory=list)
    follower_count: int | None = None
    niche: str = ""
    brand_voice: str = ""
    target_audience: str = ""


class StyleProfile(BaseModel):
    username: str
    platform: str
    hook_patterns: str = ""
    tone: str = ""
    topics: list[str] = Field(default_factory=list)
    vocabulary_style: str = ""
    hashtag_strategy: str = ""
    content_patterns: str = ""
    posting_format: str = ""
    engagement_insights: str = ""
    brand_personality: str = ""
    raw_analysis: str = ""


class GeneratedContent(BaseModel):
    text: str
    platform: str
    content_type: str
    hashtags: list[str] = Field(default_factory=list)
    notes: str = ""
