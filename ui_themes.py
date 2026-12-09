"""Discover data-driven visual themes. The original theme always exists."""

import json
import logging
import re
from dataclasses import dataclass, field
from pathlib import Path

import pygame

from constants import ASSET_DIR, SOUND_DIR, UI_FONT_FAMILY, LevelType
from ui_settings import ORIGINAL_SKIN

LOG = logging.getLogger(__name__)
THEME_ROOT = Path(ASSET_DIR) / "skins"
WINDOW_SIZE = (1280, 720)
EVENT_ART = frozenset({
    "zone_backdrop", "paper_button", "selection_light", "grain", "tip_background", "match",
    "night_paper", "corner_fan", "portrait_ring", "close", "confirm", "frame_normal",
    "frame_selected", "mist_cloud",
})
DREAMCORE_ART = EVENT_ART | frozenset({
    "board_surface", "panel_veil", "pink_flow", "dream_gradient",
    "horiz_plate", "modal_frame", "quatrefoil",
    "lotus_pod", "lotus_petal_wide", "lotus_petal_cup", "lotus_petal_side", "lotus_petal_front",
    "entry_lutos_line", "title_petal_back", "title_petal_front", "title_eye",
    "drum_face", "wrath_bkg", "leave_notify_bg", "img_confirm_bg", "common_toast_bg",
    "btn_close", "cloud_left", "cloud_right", "nice_cloud_left", "nice_cloud_right",
    "mtn_pink", "mtn_jade", "mtn_ridge",
    "emblem_chongyue", "emblem_nian", "emblem_dusk", "emblem_shu", "emblem_wang",
    "emblem_ling", "emblem_yu", "emblem_yi", "emblem_jie", "emblem_ji", "emblem_jun",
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

DREAMCORE_COLORS = EVENT_COLORS | {
    "pink": "#d65a8c",
    "pink_soft": "#f4c8da",
    "pink_deep": "#b22858",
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
    characters: dict = field(default_factory=dict)
    menu_music: Path | None = None
    ui_style: str = "standard"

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
            ui_style = data.get("ui_style", "jieyuan" if event_ui else "standard")
            if ui_style not in {"standard", "jieyuan", "dreamcore"}:
                raise ValueError("invalid UI style")
            if ui_style == "dreamcore" and not event_ui:
                raise ValueError("dreamcore UI style requires event_ui")
            extra_colors = DREAMCORE_COLORS if ui_style == "dreamcore" else (EVENT_COLORS if event_ui else {})
            colors = DEFAULT_COLORS | extra_colors | data.get("colors", {})
            for value in colors.values():
                pygame.Color(value)
            if any(color.a != 255 for color in map(pygame.Color, colors.values())):
                raise ValueError("theme colors must be opaque")
            caption = data.get("caption", "")
            fonts = _fonts(data.get("fonts", {}), root, manifest.parent)
            if not isinstance(caption, str):
                raise ValueError("invalid caption")
            motif = data.get("motif", "lattice")
            if motif not in {"lattice", "grain", "ink", "dreamcore"}:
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
            required_art = DREAMCORE_ART if ui_style == "dreamcore" else (EVENT_ART if event_ui else frozenset())
            if required_art and not required_art <= art.keys():
                raise ValueError("missing required event UI artwork")
            characters = {}
            for level_name, config in data.get("characters", {}).items():
                level = LevelType[level_name]
                if not isinstance(config, dict):
                    raise ValueError("invalid character definition")
                role = config.get("name", "")
                if not isinstance(role, str) or not role:
                    raise ValueError("character name is missing")
                resolved = {"name": role}
                for art_key in ("portrait", "large", "scene"):
                    relative = config.get(art_key)
                    if relative is None:
                        resolved[art_key] = None
                        continue
                    if not isinstance(relative, str) or Path(relative).name != relative:
                        raise ValueError("character asset must be a root asset filename")
                    path = Path(ASSET_DIR) / relative
                    if not path.is_file():
                        if art_key == "large":
                            resolved[art_key] = None
                            continue
                        raise ValueError(f"character {art_key} missing: {relative}")
                    resolved[art_key] = path
                guide = config.get("crop", [.5, .52])
                if (not isinstance(guide, list) or len(guide) != 2
                        or any(type(v) not in (int, float) or not 0.05 <= v <= .95 for v in guide)):
                    raise ValueError("invalid character crop guide")
                resolved["crop"] = tuple(float(value) for value in guide)
                characters[level] = resolved
            menu_music_name = data.get("menu_music")
            menu_music = None
            if menu_music_name:
                if not isinstance(menu_music_name, str) or Path(menu_music_name).name != menu_music_name:
                    raise ValueError("menu music must be a sound filename")
                menu_music = Path(SOUND_DIR) / menu_music_name
                if not menu_music.is_file():
                    raise ValueError(f"menu music missing: {menu_music_name}")
            themes[key] = Theme(key, name.strip(), caption, int(data.get("order", 50)),
                                colors, fonts, art, motif, event_ui, characters, menu_music, ui_style)
        except (OSError, ValueError, TypeError, KeyError, AttributeError, OverflowError,
                RecursionError, RuntimeError) as error:
            LOG.warning("Skipping skin %s: %s", key, error)

    return dict(sorted(themes.items(), key=lambda pair: (pair[1].order, pair[0])))
