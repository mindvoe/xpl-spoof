"""Data models for XPL Profile Manager."""

from dataclasses import dataclass, field
from datetime import datetime
from typing import Any


@dataclass
class DeviceProfile:
    """Represents a device profile for spoofing."""
    id: str
    manufacturer: str
    brand: str
    model: str
    device: str
    product: str
    hardware: str
    board: str
    soc: str
    cpu: int
    arch: str
    abi: str
    builds: dict[str, str]

    @property
    def latest_build(self) -> str:
        """Get the latest build fingerprint."""
        return list(self.builds.values())[-1]

    @property
    def latest_api(self) -> str:
        """Get the latest API version."""
        return list(self.builds.keys())[-1]

    @property
    def display_name(self) -> str:
        """Human-readable display name."""
        return f"{self.manufacturer} {self.model} ({self.soc})"


@dataclass
class Profile:
    """Represents a saved spoofing profile."""
    name: str
    created: str
    package: str
    device: str
    android: str
    settings: dict[str, str] = field(default_factory=dict)

    @property
    def created_dt(self) -> datetime | None:
        """Parse created timestamp."""
        try:
            return datetime.fromisoformat(self.created)
        except ValueError:
            return None

    @property
    def created_short(self) -> str:
        """Short formatted creation date."""
        dt = self.created_dt
        if dt:
            return dt.strftime("%Y-%m-%d %H:%M:%S")
        return "?"

    @property
    def settings_count(self) -> int:
        return len(self.settings)

    def to_dict(self) -> dict[str, Any]:
        return {
            "name": self.name,
            "created": self.created,
            "package": self.package,
            "device": self.device,
            "android": self.android,
            "settings": self.settings,
        }

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> "Profile":
        return cls(
            name=data.get("name", ""),
            created=data.get("created", datetime.now().isoformat()),
            package=data.get("package", ""),
            device=data.get("device", ""),
            android=data.get("android", ""),
            settings=data.get("settings", {}),
        )


@dataclass
class HookMapping:
    """Maps XPL hook to profile setting key."""
    hook: str
    setting_key: str