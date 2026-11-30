"""Discover data-driven visual themes. The original theme always exists."""

import json
import logging
import re
from dataclasses import dataclass
from pathlib import Path

import pygame

from constants import ASSET_DIR, UI_FONT_FAMILY
from ui_settings import ORIGINAL_SKIN

LOG = logging.getLogger(__name__)
THEME_ROOT = Path(ASSET_DIR) / "skins"
WINDOW_SIZE = (1280, 720)
EVENT_ART = frozenset({
    "zone_backdrop", "paper_button", "selection_light", "grain", "tip_background", "match",
    "night_paper", "corner_fan", "portrait_ring", "close", "confirm", "frame_normal",
    "frame_selected", "mist_cloud",
})

DEFAULT_COLORS = {
    "background": "#151a22", "panel": "#222630", "raised": "#303848",
    "hover": "#384866", "line": "#566378", "accent": "#e4c275",
    "text": "#f3f2ec", "muted": "#b7bdc6", "on_accent": "#201912",
    "board": "#d6b989", "grid": "#574635", "danger": "#fa9b86",
    "ice": "#9ad6e7", "growth": "#c3da8d",
    "black_light": "#687074", "black_dark": "#171d21",
    "white_light": "#fffff8", "white_dark": "#a8a294",
}

EVENT_COLORS = {
    "ink": "#18201e",
    "trim": "#a39b77",
}


@dataclass(frozen=True)
class Theme:
    key: str
    name: str
    caption: str
    order: int
    colors: dict
    fonts: dict
    art: dict
    motif: str
    event_ui: bool = False

    def color(self, name: str) -> pygame.Color:
        return pygame.Color(self.colors[name])

    def font(self, role: str, size: int, bold: bool = False) -> pygame.font.Font:
        spec = self.fonts.get(role, UI_FONT_FAMILY)
        if isinstance(spec, dict):
            size = round(size * spec["scale"])
            if spec["file"] is not None:
                try:
                    font = pygame.font.Font(spec["file"], size)
                    font.set_bold(bold)
                    return font
                except (OSError, pygame.error):
                    LOG.warning("Cannot load font %s for skin %s", spec["file"], self.key)
            names = spec["families"]
        else:
            names = spec
        return pygame.font.SysFont(names, size, bold=bold)


ORIGINAL = Theme(
    ORIGINAL_SKIN, "旧皮肤", "原版保底", 20, DEFAULT_COLORS,
    {"display": UI_FONT_FAMILY, "body": UI_FONT_FAMILY, "number": "Consolas"},
    {}, "lattice",
)


def _asset(root: Path, directory: Path, relative: str) -> Path:
    relative_path = Path(relative)
    asset = (directory / relative_path).resolve()
    if relative_path.is_absolute() or not asset.is_relative_to(root.resolve()):
        raise ValueError("asset path escapes the theme directory")
    return asset


def _fonts(data: dict, root: Path, directory: Path) -> dict:
    fonts = {}
    for role, spec in data.items():
        if isinstance(spec, str):
            fonts[role] = spec
        elif isinstance(spec, dict):
            path = _asset(root, directory, spec["file"]) if "file" in spec else None
            if path is not None and not path.is_file():
                raise ValueError(f"font missing: {path.name}")
            families = spec.get("families", UI_FONT_FAMILY)
            scale = float(spec.get("scale", 1))
            if not isinstance(families, str) or not 0.85 <= scale <= 1.12:
                raise ValueError("invalid font roles")
            fonts[role] = {"file": path, "families": families, "scale": scale}
        else:
            raise ValueError("invalid font role")
    return fonts


def discover_themes(root: Path = THEME_ROOT) -> dict[str, Theme]:
    themes = {ORIGINAL_SKIN: ORIGINAL}
    for manifest in sorted(root.glob("*/theme.json")):
        key = manifest.parent.name
        if key == ORIGINAL_SKIN or not re.fullmatch(r"[a-z][a-z0-9_]{0,39}", key):
            continue
        try:
            data = json.loads(manifest.read_text(encoding="utf-8"))
            name = data["name"]
            if not isinstance(name, str) or not 1 <= len(name.strip()) <= 24:
                raise ValueError("invalid name")
            event_ui = data.get("event_ui", False)
            if not isinstance(event_ui, bool):
                raise ValueError("invalid event UI switch")
            colors = DEFAULT_COLORS | (EVENT_COLORS if event_ui else {}) | data.get("colors", {})
            for value in colors.values():
                pygame.Color(value)
            if any(color.a != 255 for color in map(pygame.Color, colors.values())):
                raise ValueError("theme colors must be opaque")
            caption = data.get("caption", "")
            fonts = _fonts(data.get("fonts", {}), root, manifest.parent)
            if not isinstance(caption, str):
                raise ValueError("invalid caption")
            motif = data.get("motif", "lattice")
            if motif not in {"lattice", "grain", "ink"}:
                raise ValueError("invalid motif")
            art = {}
            for role, relative in data.get("art", {}).items():
                asset = _asset(root, manifest.parent, relative)
                if asset.is_file():
                    art[role] = asset
                elif role == "menu":
                    raise ValueError("menu art is missing")
            if "menu" not in art:
                raise ValueError("missing menu art")
            if event_ui and not EVENT_ART <= art.keys():
                raise ValueError("missing required event UI artwork")
            themes[key] = Theme(key, name.strip(), caption, int(data.get("order", 50)),
                                colors, fonts, art, motif, event_ui)
        except (OSError, ValueError, TypeError, KeyError, AttributeError, OverflowError,
                RecursionError, RuntimeError) as error:
            LOG.warning("Skipping skin %s: %s", key, error)

    return dict(sorted(themes.items(), key=lambda pair: (pair[1].order, pair[0])))
