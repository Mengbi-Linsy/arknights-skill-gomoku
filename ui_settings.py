"""Load and save the four presentation settings independently of game state."""

import json
import math
import os
from dataclasses import asdict, dataclass
from pathlib import Path
from tempfile import NamedTemporaryFile

from constants import SOUND_EFFECT_VOLUME

ORIGINAL_SKIN = "original"
DEFAULT_SKIN = "jade_lattice"


def settings_path() -> Path:
    override = os.environ.get("SUI_GOMOKU_SETTINGS")
    if override:
        return Path(override)
    local = Path(os.environ.get("LOCALAPPDATA") or Path.home() / ".config")
    return local / "SuiGomoku" / "settings.json"


def _volume(value, default: float) -> float:
    if type(value) not in (int, float):
        return default
    if 0 <= value <= 1 and math.isfinite(value):
        return float(value)
    return default


@dataclass(frozen=True)
class Settings:
    master: float = 1.0
    effects: float = SOUND_EFFECT_VOLUME
    match_effects: bool = True
    skin: str = DEFAULT_SKIN

    @classmethod
    def load(cls, path: Path):
        try:
            data = json.loads(path.read_text(encoding="utf-8"))
        except (OSError, ValueError, RecursionError):
            return cls()
        if not isinstance(data, dict):
            return cls()
        defaults = cls()
        return cls(
            master=_volume(data.get("master"), defaults.master),
            effects=_volume(data.get("effects"), defaults.effects),
            match_effects=data["match_effects"]
            if isinstance(data.get("match_effects"), bool) else defaults.match_effects,
            skin=data["skin"] if isinstance(data.get("skin"), str) else defaults.skin,
        )

    def save(self, path: Path) -> None:
        path.parent.mkdir(parents=True, exist_ok=True)
        temporary = None
        try:
            with NamedTemporaryFile(
                mode="w", encoding="utf-8", dir=path.parent, prefix=".settings-",
                suffix=".tmp", delete=False,
            ) as stream:
                temporary = Path(stream.name)
                json.dump(asdict(self), stream, indent=2, ensure_ascii=False)
                stream.write("\n")
            temporary.replace(path)
        finally:
            if temporary is not None:
                temporary.unlink(missing_ok=True)
