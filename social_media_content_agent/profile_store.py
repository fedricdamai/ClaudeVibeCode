from __future__ import annotations

import json
from pathlib import Path

from social_media_content_agent.models import ProfileData, StyleProfile


class ProfileStore:
    """Persists profile data and learned style profiles to disk as JSON."""

    def __init__(self, storage_dir: str | Path = "profiles"):
        self.storage_dir = Path(storage_dir)
        self.storage_dir.mkdir(parents=True, exist_ok=True)

    def _profile_path(self, username: str, platform: str) -> Path:
        return self.storage_dir / f"{platform}_{username}_profile.json"

    def _style_path(self, username: str, platform: str) -> Path:
        return self.storage_dir / f"{platform}_{username}_style.json"

    def save_profile(self, profile: ProfileData) -> Path:
        path = self._profile_path(profile.username, profile.platform)
        path.write_text(profile.model_dump_json(indent=2))
        return path

    def load_profile(self, username: str, platform: str) -> ProfileData | None:
        path = self._profile_path(username, platform)
        if not path.exists():
            return None
        return ProfileData.model_validate_json(path.read_text())

    def save_style(self, style: StyleProfile) -> Path:
        path = self._style_path(style.username, style.platform)
        path.write_text(style.model_dump_json(indent=2))
        return path

    def load_style(self, username: str, platform: str) -> StyleProfile | None:
        path = self._style_path(username, platform)
        if not path.exists():
            return None
        return StyleProfile.model_validate_json(path.read_text())

    def list_profiles(self) -> list[tuple[str, str]]:
        results = []
        for path in self.storage_dir.glob("*_profile.json"):
            data = json.loads(path.read_text())
            results.append((data.get("username", ""), data.get("platform", "")))
        return results

    def list_trained(self) -> list[tuple[str, str]]:
        results = []
        for path in self.storage_dir.glob("*_style.json"):
            data = json.loads(path.read_text())
            results.append((data.get("username", ""), data.get("platform", "")))
        return results
