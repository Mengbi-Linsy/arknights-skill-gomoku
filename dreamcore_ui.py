"""Pink-dominant, celadon-accented Chinese Dreamcore Jieyuan UI kit (`dreamcore_jieyuan`).

Completely independent visual, layout, and animation engine for the 5th skin
without modifying `JieyuanUI` (`jade_lattice`) or any legacy skin path.
Pure Pygame implementation (zero PIL/numpy runtime dependencies).
"""

from functools import lru_cache
import math

import pygame

from branding import GAME_TITLE
from constants import BOSS_POEMS, LevelType, SKILL_TIPS, SkillType

TYPE = {"title": 72, "action": 20, "note": 16}

SETTINGS_RECT = pygame.Rect(1037, 24, 118, 40)
EXIT_RECT = pygame.Rect(1163, 24, 102, 40)
PAUSE_RECT = pygame.Rect(1160, 18, 98, 34)

DREAMCORE_BOARD_RECT = pygame.Rect(344, 52, 616, 616)
DREAMCORE_BOARD_ORIGIN = (372, 80)

LOTUS_INTRO_MS = 1000
TICKET_TEAR_MS = 380

# 4 Shrines on official Jieyuan garden_map.jpg <-> 4 Admission Tickets
SHRINE_TICKETS = (
    ("normal", "迎客樓", "普通模式", "经典关卡闯关", "NO.001", (206, 363), (206, 536)),
    ("blitz",  "回望門", "快棋模式", "每手限时五秒", "NO.002", (432, 222), (430, 392)),
    ("pvp",    "錄籍塔", "本地双人", "同机黑白对弈", "NO.003", (644, 374), (740, 528)),
    ("net",    "藏寶閣", "网络对战", "联机执子博弈", "NO.004", (1072, 298), (1074, 474)),
)

SKILL_SUBTITLES = {
    SkillType.BOMB: "清九宫棋子",
    SkillType.FREEZE: "封锁交点",
    SkillType.UNDO: "回溯一手",
    SkillType.SHIFT: "随机移子",
    SkillType.PUNCH: "贯列尽除",
    SkillType.PLANT: "播种蔓延",
}

LEVEL_ORDINALS = {
    LevelType.LEVEL_1_CHONGYUE: "第 一 关",
    LevelType.LEVEL_2_NIAN: "第 二 关",
    LevelType.LEVEL_3_DUSK: "第 三 关",
    LevelType.LEVEL_4_SHU: "第 四 关",
    LevelType.LEVEL_5_WANG: "第 五 关",
    LevelType.LEVEL_6_JIE: "第 六 关",
    LevelType.LEVEL_7_YI: "第 七 关",
    LevelType.LEVEL_8_JI: "第 八 关",
    LevelType.LEVEL_9_JUN: "第 九 关",
    LevelType.LEVEL_10_LING: "第 十 关",
    LevelType.LEVEL_11_YU: "第 十一 关",
    LevelType.LEVEL_0_Doctor: "隐 藏 关",
    LevelType.LEVEL_TEST: "测 试 关",
}

# Per-character theme tokens (outer bezel, inner bezel, star points, LongCang name,
# Small Seal chop, restrained slim plaque accents, 6x-SSAA emblem role, D2 dual-portrait tuning)
CHARACTER_PROFILES = {
    LevelType.LEVEL_1_CHONGYUE: {
        "name": "重岳", "seal": "朔", "tag": "chongyue", "emblem": "emblem_chongyue",
        # Steady, dignified antique umber-brown (沉稳古棕，非亮金)
        "bezel_outer": (107, 74, 53), "bezel_inner": (176, 145, 122), "star_col": (99, 69, 50),
        "name_rgb": (74, 46, 30), "chop_rgb": (140, 58, 46), "ink_rgb": (68, 44, 30),
        "border_rgb": (118, 82, 58), "trim_rgb": (178, 146, 118), "paper_rgb": (251, 244, 238),
        "d2": (820, 282, 286, 122, 116, 555), "weiqi": False,
        "poem": ("烽动鼓鸣 千军即发", "武极弭乱 亦能致乱"),
    },
    LevelType.LEVEL_2_NIAN: {
        "name": "年", "seal": "年", "tag": "nian", "emblem": "emblem_nian",
        "bezel_outer": (164, 56, 76), "bezel_inner": (222, 148, 162), "star_col": (158, 50, 72),
        "name_rgb": (136, 32, 54), "chop_rgb": (178, 44, 68), "ink_rgb": (92, 28, 42),
        "border_rgb": (174, 62, 82), "trim_rgb": (218, 156, 116), "paper_rgb": (253, 243, 245),
        "d2": (820, 270, 296, 124, 124, 548), "weiqi": False,
        "poem": ("凡物之变 日夜不息", "泡影无踪 唯付一笑"),
    },
    LevelType.LEVEL_3_DUSK: {
        "name": "夕", "seal": "夕", "tag": "ink", "emblem": "emblem_dusk",
        "bezel_outer": (62, 110, 106), "bezel_inner": (146, 188, 184), "star_col": (52, 102, 98),
        "name_rgb": (36, 79, 76), "chop_rgb": (56, 108, 104), "ink_rgb": (36, 66, 64),
        "border_rgb": (70, 120, 115), "trim_rgb": (144, 186, 180), "paper_rgb": (245, 250, 248),
        "d2": (850, 264, 292, 140, 118, 556), "weiqi": False,
        "poem": ("良辰美景 自有去时", "未若画中 墨香长留"),
    },
    LevelType.LEVEL_4_SHU: {
        "name": "黍", "seal": "黍", "tag": "shu", "emblem": "emblem_shu",
        "bezel_outer": (74, 125, 96), "bezel_inner": (154, 196, 170), "star_col": (66, 118, 88),
        "name_rgb": (42, 92, 65), "chop_rgb": (62, 120, 86), "ink_rgb": (38, 74, 54),
        "border_rgb": (80, 134, 102), "trim_rgb": (156, 196, 166), "paper_rgb": (244, 250, 246),
        "d2": (800, 254, 304, 122, 124, 550), "weiqi": False,
        "poem": ("枯田万亩 静守千年", "壤成膏沃 百谷丰登"),
    },
    LevelType.LEVEL_5_WANG: {
        "name": "望", "seal": "望", "tag": "wang", "emblem": "emblem_wang",
        "bezel_outer": (42, 44, 50), "bezel_inner": (152, 154, 162), "star_col": (34, 36, 42),
        "name_rgb": (32, 34, 42), "chop_rgb": (36, 38, 46), "ink_rgb": (32, 34, 40),
        "border_rgb": (50, 52, 60), "trim_rgb": (150, 152, 162), "paper_rgb": (250, 249, 252),
        "d2": (830, 292, 286, 124, 122, 552), "weiqi": True,
        "poem": ("棋逢对手 相与有成", "弈枰胜负 谋定看天"),
    },
    LevelType.LEVEL_6_JIE: {
        "name": "颉", "seal": "颉", "tag": "chongyue", "emblem": "emblem_jie",
        "bezel_outer": (122, 94, 62), "bezel_inner": (196, 174, 132), "star_col": (109, 82, 52),
        "name_rgb": (84, 62, 36), "chop_rgb": (154, 60, 66), "ink_rgb": (74, 56, 36),
        "border_rgb": (132, 104, 70), "trim_rgb": (198, 176, 134), "paper_rgb": (250, 246, 238),
        "d2": (820, 272, 292, 154, 118, 554), "weiqi": False,
        "poem": ("竹简青编 载录沧桑", "墨痕留韵 古卷长明"),
    },
    LevelType.LEVEL_7_YI: {
        "name": "易", "seal": "易", "tag": "yi", "emblem": "emblem_yi",
        "bezel_outer": (168, 84, 124), "bezel_inner": (139, 189, 180), "star_col": (142, 68, 104),
        "name_rgb": (110, 40, 76), "chop_rgb": (178, 56, 104), "ink_rgb": (84, 38, 62),
        "border_rgb": (182, 90, 134), "trim_rgb": (138, 190, 180), "paper_rgb": (253, 243, 248),
        "d2": (820, 272, 292, 156, 118, 554), "weiqi": False,
        "poem": ("移步换景 尘缘如梦", "界园花影 岁岁相逢"),
    },
    LevelType.LEVEL_8_JI: {
        "name": "绩", "seal": "绩", "tag": "nian", "emblem": "emblem_ji",
        "bezel_outer": (123, 59, 80), "bezel_inner": (214, 176, 116), "star_col": (112, 50, 72),
        "name_rgb": (92, 36, 56), "chop_rgb": (146, 54, 78), "ink_rgb": (80, 34, 50),
        "border_rgb": (134, 66, 88), "trim_rgb": (214, 174, 110), "paper_rgb": (251, 243, 246),
        "d2": (820, 272, 292, 152, 118, 554), "weiqi": False,
        "poem": ("金梭穿梭 经纬成章", "锦绣千重 织就山河"),
    },
    LevelType.LEVEL_9_JUN: {
        "name": "均", "seal": "均", "tag": "jun", "emblem": "emblem_jun",
        "bezel_outer": (100, 76, 150), "bezel_inner": (184, 164, 220), "star_col": (88, 66, 138),
        "name_rgb": (70, 50, 116), "chop_rgb": (106, 76, 158), "ink_rgb": (60, 44, 96),
        "border_rgb": (112, 86, 164), "trim_rgb": (186, 168, 222), "paper_rgb": (248, 245, 252),
        "d2": (820, 272, 292, 152, 118, 554), "weiqi": False,
        "poem": ("星河垂衡 权度万象", "清辉无偏 静守太和"),
    },
    LevelType.LEVEL_10_LING: {
        "name": "令", "seal": "令", "tag": "ink", "emblem": "emblem_ling",
        "bezel_outer": (56, 114, 142), "bezel_inner": (150, 200, 220), "star_col": (47, 104, 132),
        "name_rgb": (33, 81, 107), "chop_rgb": (56, 116, 146), "ink_rgb": (36, 70, 92),
        "border_rgb": (68, 130, 160), "trim_rgb": (160, 206, 224), "paper_rgb": (243, 249, 252),
        "d2": (840, 294, 292, 122, 122, 550), "weiqi": False,
        "poem": ("壶中日月 醉里乾坤", "清风入袖 诗酒乘云"),
    },
    LevelType.LEVEL_11_YU: {
        "name": "余", "seal": "余", "tag": "nian", "emblem": "emblem_yu",
        "bezel_outer": (173, 63, 76), "bezel_inner": (228, 162, 150), "star_col": (162, 56, 70),
        "name_rgb": (139, 40, 54), "chop_rgb": (184, 56, 74), "ink_rgb": (96, 34, 44),
        "border_rgb": (184, 72, 86), "trim_rgb": (224, 166, 130), "paper_rgb": (253, 245, 243),
        "d2": (840, 280, 292, 126, 124, 550), "weiqi": False,
        "poem": ("红灯映灶 烟火相逢", "一碗清欢 岁暖人间"),
    },
}

DEFAULT_PROFILE = {
    "name": "岁陵对弈", "seal": "弈", "tag": "yi", "emblem": "emblem_yi",
    "bezel_outer": (176, 92, 128), "bezel_inner": (136, 184, 174), "star_col": (106, 152, 142),
    "name_rgb": (88, 34, 62), "chop_rgb": (188, 46, 84), "ink_rgb": (74, 38, 58),
    "border_rgb": (184, 102, 138), "trim_rgb": (136, 182, 172), "paper_rgb": (253, 243, 248),
    "d2": (820, 272, 292, 154, 118, 550), "weiqi": False,
    "poem": ("落子生烟 浮光入梦", "花落青枰 静待知音"),
}


def _tint_surface(surf: pygame.Surface, rgb: tuple[int, int, int], strength: float) -> pygame.Surface:
    """Fast C-speed RGB tint preserving original alpha 100% cleanly."""
    out = surf.copy()
    if strength <= 0.0:
        return out
    keep = max(0, min(255, round((1.0 - strength) * 255)))
    out.fill((keep, keep, keep, 255), special_flags=pygame.BLEND_RGBA_MULT)
    add = tuple(max(0, min(255, round(c * strength))) for c in rgb)
    out.fill((*add, 0), special_flags=pygame.BLEND_RGBA_ADD)
    return out


def _apply_alpha(surf: pygame.Surface, opacity: float) -> pygame.Surface:
    out = surf.copy()
    a = max(0, min(255, round(opacity * 255)))
    out.fill((255, 255, 255, a), special_flags=pygame.BLEND_RGBA_MULT)
    return out


@lru_cache(maxsize=64)
def _feather_mask(size: tuple[int, int], fade_left: float, fade_right: float,
                  fade_top: float, fade_bottom: float, radial_soft: float) -> pygame.Surface:
    """Build silky-smooth edge/radial feathering mask via low-res grid + smoothscale."""
    gw, gh = 64, 64
    grid = pygame.Surface((gw, gh), pygame.SRCALPHA)
    for y in range(gh):
        ny = y / (gh - 1)
        fy = 1.0
        if fade_top > 0.0:
            fy *= min(1.0, ny / fade_top) ** 1.4
        if fade_bottom > 0.0:
            fy *= min(1.0, (1.0 - ny) / fade_bottom) ** 1.4
        dy = (ny - 0.5) * 2.0
        for x in range(gw):
            nx = x / (gw - 1)
            m = fy
            if fade_left > 0.0:
                m *= min(1.0, nx / fade_left) ** 1.4
            if fade_right > 0.0:
                m *= min(1.0, (1.0 - nx) / fade_right) ** 1.4
            if radial_soft > 0.0:
                dx = (nx - 0.5) * 2.0
                dist = math.hypot(dx, dy)
                m *= max(0.0, min(1.0, (1.0 - dist) / radial_soft)) ** 1.25
            grid.set_at((x, y), (255, 255, 255, round(max(0.0, min(1.0, m)) * 255)))
    return pygame.transform.smoothscale(grid, size)


def _feather_surface(surf: pygame.Surface, fade_left: float = 0.0, fade_right: float = 0.0,
                     fade_top: float = 0.0, fade_bottom: float = 0.0,
                     radial_soft: float = 0.0) -> pygame.Surface:
    out = surf.copy()
    mask = _feather_mask(out.get_size(), fade_left, fade_right, fade_top, fade_bottom, radial_soft)
    out.blit(mask, (0, 0), special_flags=pygame.BLEND_RGBA_MULT)
    return out


@lru_cache(maxsize=96)
def _ellipse_glow_surface(rx: int, ry: int, rgb: tuple[int, int, int],
                          peak_alpha: int, power_tenths: int = 22) -> pygame.Surface:
    """Silky-smooth radial feathered elliptical glow (zero hard box, zero banding)."""
    pad = 10
    w, h = max(4, rx * 2 + pad * 2), max(4, ry * 2 + pad * 2)
    gw, gh = 56, 56
    grid = pygame.Surface((gw, gh), pygame.SRCALPHA)
    power = power_tenths / 10.0
    r_frac = rx / max(1.0, rx + pad)
    ry_frac = ry / max(1.0, ry + pad)
    for y in range(gh):
        dy = ((y / (gh - 1)) * 2.0 - 1.0) / max(0.05, ry_frac)
        for x in range(gw):
            dx = ((x / (gw - 1)) * 2.0 - 1.0) / max(0.05, r_frac)
            dist = math.hypot(dx, dy)
            if dist < 1.0:
                a = round(((1.0 - dist) ** power) * peak_alpha)
                if a > 0:
                    grid.set_at((x, y), (*rgb, a))
    return pygame.transform.smoothscale(grid, (w, h))


def _vertical_gradient(size: tuple[int, int], top_rgb: tuple[int, int, int],
                       bot_rgb: tuple[int, int, int], alpha: int = 255) -> pygame.Surface:
    w, h = size
    strip = pygame.Surface((1, max(1, h)), pygame.SRCALPHA)
    denom = max(1, h - 1)
    for y in range(h):
        t = y / denom
        c = tuple(round(top_rgb[i] * (1.0 - t) + bot_rgb[i] * t) for i in range(3))
        strip.set_at((0, y), (*c, alpha))
    return pygame.transform.scale(strip, (w, h))


def _scallop_mask(w: int, h: int, top_sc: bool, bot_sc: bool) -> pygame.Surface:
    m = pygame.Surface((w, h), pygame.SRCALPHA)
    m.fill((255, 255, 255, 255))
    r, step = 4, 12
    if top_sc:
        for sx in range(step // 2, w, step):
            pygame.draw.circle(m, (0, 0, 0, 0), (sx, 0), r)
    if bot_sc:
        for sx in range(step // 2, w, step):
            pygame.draw.circle(m, (0, 0, 0, 0), (sx, h), r)
    return m


class DreamcoreJieyuanUI:
    """Pink-dominant, celadon-accented Chinese Dreamcore Jieyuan UI engine."""

    settings_rect = SETTINGS_RECT
    exit_rect = EXIT_RECT
    pause_rect = PAUSE_RECT
    board_rect = DREAMCORE_BOARD_RECT
    board_origin = DREAMCORE_BOARD_ORIGIN

    def __init__(self, ui, art):
        self.ui = ui
        self.screen = ui.screen
        self.art = art
        self._menu_entered_at: int | None = None
        self._intro_override: float | None = None
        self._shrine_rects: dict[str, pygame.Rect] = {}
        self._ticket_rects: dict[str, pygame.Rect] = {}
        self._tear_mode: str | None = None
        self._tear_started: int = 0
        self._tear_override: float | None = None

    # ------------------------------------------------------------------
    # Ticket tear-off & lotus intro lifecycle hooks (used by app.py & QA)
    # ------------------------------------------------------------------

    @property
    def pending_tear_mode(self) -> str | None:
        return self._tear_mode

    def reset_menu_intro(self) -> None:
        self._menu_entered_at = pygame.time.get_ticks()
        self._intro_override = None

    def set_menu_intro_progress(self, progress: float | None) -> None:
        """Override lotus bloom progress [0..1] for deterministic visual testing."""
        self._intro_override = progress

    def start_ticket_tear(self, mode_key: str) -> None:
        self._tear_mode = mode_key
        self._tear_started = pygame.time.get_ticks()
        self._tear_override = None

    def set_ticket_tear_progress(self, mode_key: str | None, progress: float | None) -> None:
        """Override ticket tear state for deterministic screenshot capture."""
        self._tear_mode = mode_key
        self._tear_override = progress

    def cancel_ticket_tear(self) -> None:
        self._tear_mode = None
        self._tear_override = None

    def ticket_tear_ready(self) -> str | None:
        if self._tear_mode is None:
            return None
        if self._tear_override is not None:
            return self._tear_mode if self._tear_override >= 1.0 else None
        if pygame.time.get_ticks() - self._tear_started >= TICKET_TEAR_MS:
            mode = self._tear_mode
            self._tear_mode = None
            return mode
        return None

    def finish_ticket_tear(self) -> str | None:
        mode = self._tear_mode
        self._tear_mode = None
        self._tear_override = None
        return mode

    def mode_hit(self, mouse_x: int, mouse_y: int) -> str | None:
        for key, rect in self._ticket_rects.items():
            if rect.collidepoint(mouse_x, mouse_y):
                return key
        for key, rect in self._shrine_rects.items():
            if rect.collidepoint(mouse_x, mouse_y):
                return key
        return None

    # ------------------------------------------------------------------
    # Cached primitive helpers
    # ------------------------------------------------------------------

    @lru_cache(maxsize=96)
    def _scaled(self, role: str, size: tuple[int, int]) -> pygame.Surface:
        source = self.art[role]
        return source if source.get_size() == size else pygame.transform.smoothscale(source, size)

    @lru_cache(maxsize=24)
    def _cover(self, role: str, size: tuple[int, int]) -> pygame.Surface:
        source = self.art[role]
        w, h = size
        scale = max(w / source.get_width(), h / source.get_height())
        dims = (max(w, round(source.get_width() * scale)), max(h, round(source.get_height() * scale)))
        scaled = pygame.transform.smoothscale(source, dims)
        crop = pygame.Rect((dims[0] - w) // 2, (dims[1] - h) // 2, w, h)
        return scaled.subsurface(crop).copy()

    @lru_cache(maxsize=64)
    def _tinted(self, role: str, size: tuple[int, int], rgb: tuple[int, int, int],
                strength_pct: int, opacity_pct: int = 100) -> pygame.Surface:
        surf = _tint_surface(self._scaled(role, size), rgb, strength_pct / 100.0)
        if opacity_pct < 100:
            surf = _apply_alpha(surf, opacity_pct / 100.0)
        return surf

    def _blit_glow(self, target: pygame.Surface, cx: int, cy: int, rx: int, ry: int,
                   rgb: tuple[int, int, int], peak_alpha: int = 165, power_tenths: int = 22) -> None:
        glow = _ellipse_glow_surface(rx, ry, rgb, peak_alpha, power_tenths)
        target.blit(glow, glow.get_rect(center=(cx, cy)))

    def _render_text(self, value: str, role: str, size: int, color: tuple[int, int, int],
                     *, stroke_rgb: tuple[int, int, int] | None = None, stroke_w: int = 0,
                     shadow_rgb: tuple[int, int, int] | None = None,
                     max_width: int | None = None, bold: bool = False) -> pygame.Surface:
        font = self.ui.font(role, size, bold)
        if max_width is not None:
            shortened = value
            while shortened and font.size(value)[0] > max_width:
                shortened = shortened[:-1]
                value = shortened + "…"
        fg = font.render(value, True, color)
        if stroke_w <= 0 and shadow_rgb is None:
            return fg
        pad = max(stroke_w + 1, 2)
        surf = pygame.Surface((fg.get_width() + pad * 2, fg.get_height() + pad * 2), pygame.SRCALPHA)
        if stroke_rgb is not None and stroke_w > 0:
            st = font.render(value, True, stroke_rgb)
            steps = max(8, stroke_w * 6)
            for i in range(steps):
                ang = (2.0 * math.pi * i) / steps
                ox = round(math.cos(ang) * stroke_w)
                oy = round(math.sin(ang) * stroke_w)
                surf.blit(st, (pad + ox, pad + oy))
        elif shadow_rgb is not None:
            sh = font.render(value, True, shadow_rgb)
            surf.blit(sh, (pad, pad + 1))
        surf.blit(fg, (pad, pad))
        return surf

    def _blit_text(self, target: pygame.Surface, value: str, xy: tuple[int, int],
                   size: int, color: tuple[int, int, int], *, role: str = "body",
                   anchor: str = "center", stroke_rgb: tuple[int, int, int] | None = None,
                   stroke_w: int = 0, shadow_rgb: tuple[int, int, int] | None = None,
                   max_width: int | None = None, bold: bool = False) -> pygame.Rect:
        surf = self._render_text(
            value, role, size, color, stroke_rgb=stroke_rgb, stroke_w=stroke_w,
            shadow_rgb=shadow_rgb, max_width=max_width, bold=bold,
        )
        rect = surf.get_rect(**{anchor: xy})
        target.blit(surf, rect)
        return rect

    def _draw_seal_chop(self, target: pygame.Surface, cx: int, cy: int, half: int,
                        char: str, chop_rgb: tuple[int, int, int], font_size: int) -> None:
        outer = pygame.Rect(cx - half, cy - half, half * 2, half * 2)
        pygame.draw.rect(target, (*chop_rgb, 242), outer, border_radius=3)
        inner = outer.inflate(-6, -6)
        pygame.draw.rect(target, (255, 238, 243, 145), inner, width=1, border_radius=2)
        self._blit_text(target, char, (cx, cy + 1), font_size, (255, 249, 251), role="seal", anchor="center")

    # ------------------------------------------------------------------
    # Compatibility helpers matching JieyuanUI interface
    # ------------------------------------------------------------------

    def image(self, role, rect, *, align="center"):
        source = self.art[role]
        size = source.get_rect().fit(pygame.Rect((0, 0), rect.size)).size
        image = self._scaled(role, size)
        dest = image.get_rect(**{align: getattr(rect, align)})
        self.screen.blit(image, dest)

    def wash_image(self, role, rect, opacity, *, align="center"):
        source = self.art[role]
        fitted = source.get_rect().fit(pygame.Rect((0, 0), rect.size))
        image = _apply_alpha(self._scaled(role, fitted.size), opacity / 255.0)
        self.screen.blit(image, image.get_rect(**{align: getattr(rect, align)}))

    @staticmethod
    def corners(rect, cut):
        if cut <= 0:
            return [rect.topleft, (rect.right - 1, rect.top),
                    (rect.right - 1, rect.bottom - 1), (rect.left, rect.bottom - 1)]
        x, y, r, b = rect.left, rect.top, rect.right - 1, rect.bottom - 1
        return [(x + cut, y), (r - cut, y), (r, y + cut), (r, b - cut),
                (r - cut, b), (x + cut, b), (x, b - cut), (x, y + cut)]

    def outline(self, rect, cut=10, *, accent_pink=True):
        pts = self.corners(rect, cut)
        pygame.draw.lines(self.screen, (214, 164, 186), True, pts, 1)
        if accent_pink and rect.width >= 60 and rect.height >= 40:
            reach = min(14, max(6, cut + 2))
            x, y, r, b = rect.left + 3, rect.top + 3, rect.right - 4, rect.bottom - 4
            pygame.draw.lines(self.screen, (108, 164, 152), False, [(x, y + reach), (x, y), (x + reach, y)], 2)
            pygame.draw.lines(self.screen, (214, 90, 140), False, [(r - reach, b), (r, b), (r, b - reach)], 2)

    def action_bounds(self, rect):
        return rect

    def chromatic_text(self, value, xy, size, *, role="event_title", anchor="topleft",
                       bold=False, max_width=None, color="text", offset=1):
        """Render clean calligraphic dark-plum headline with subtle pearlescent halo."""
        rgb = tuple(self.ui.c(color)[:3])
        return self._blit_text(
            self.screen, value, xy, size, rgb, role=role, anchor=anchor,
            stroke_rgb=(255, 248, 251), stroke_w=1, max_width=max_width, bold=False,
        )

    def divider(self, a, b):
        """Delicate pink-celadon ribbon divider (img_confirm_bg)."""
        w = max(8, abs(b[0] - a[0]))
        x = min(a[0], b[0])
        y = a[1] - 1
        rib = self._tinted("img_confirm_bg", (w, 3), (218, 150, 178), 25, opacity_pct=68)
        self.screen.blit(rib, (x, y))

    def slider_knob(self, center):
        knob = self._tinted("drum_face", (22, 22), (236, 128, 168), 45)
        self.screen.blit(knob, knob.get_rect(center=center))

    def modal_seal(self, xy, char="园"):
        self._draw_seal_chop(self.screen, xy[0], xy[1], 11, char, (204, 54, 86), 14)

    # ------------------------------------------------------------------
    # MAIN MENU: Real 5-piece lotus bloom + F1 Small Seal '岁陵' + T2 tickets
    # ------------------------------------------------------------------

    @lru_cache(maxsize=2)
    def _menu_backdrop(self, size: tuple[int, int]) -> pygame.Surface:
        w, h = size
        canvas = pygame.Surface(size).convert()
        garden = self._cover("zone_backdrop", size)
        canvas.blit(garden, (0, 0))
        # Subtle luminous lift so garden architecture stays bright & dreamy
        lift = pygame.Surface(size, pygame.SRCALPHA)
        lift.fill((255, 244, 249, 24))
        canvas.blit(lift, (0, 0))

        # Soft sakura-celadon sky veil feathered gently across top 34% and bottom 16%
        sky = self._cover("dream_gradient", size).convert_alpha()
        strip = pygame.Surface((1, h), pygame.SRCALPHA)
        for y in range(h):
            ny = y / max(1, h - 1)
            m = 0.14
            if ny < 0.34:
                m += 0.44 * ((1.0 - ny / 0.34) ** 1.35)
            if ny > 0.84:
                m += 0.28 * (((ny - 0.84) / 0.16) ** 1.4)
            strip.set_at((0, y), (255, 255, 255, round(min(1.0, m) * 255)))
        sky.blit(pygame.transform.scale(strip, size), (0, 0), special_flags=pygame.BLEND_RGBA_MULT)
        canvas.blit(sky, (0, 0))

        # Sculpted flanking corner clouds
        cl_l = _apply_alpha(self._scaled("nice_cloud_left", (150, 114)), 0.72)
        cl_r = _apply_alpha(self._scaled("nice_cloud_right", (150, 114)), 0.72)
        canvas.blit(cl_l, (18, 20))
        canvas.blit(cl_r, (w - 216, 72))
        return canvas

    @lru_cache(maxsize=28)
    def _lotus_frame(self, step: int, scale_pct: int = 72) -> pygame.Surface:
        """Assemble real 5-piece official blooming lotus + back 360-deg star-petal halo."""
        p = step / 24.0
        ease = 1.0 - (1.0 - p) ** 3
        scale = scale_pct / 100.0
        cw, ch = round(310 * scale), round(300 * scale)
        canvas = pygame.Surface((cw, ch), pygame.SRCALPHA)
        cx, cy = cw // 2, round(136 * scale)

        # Back Layer 1: Curved official lotus stem
        stem_src = self.art["entry_lutos_line"]
        sh = max(12, round(125 * scale * (0.55 + 0.45 * ease)))
        sw = max(6, round(stem_src.get_width() * sh / max(1, stem_src.get_height())))
        st = _apply_alpha(pygame.transform.smoothscale(stem_src, (sw, sh)), 0.90)
        canvas.blit(st, (cx - sw // 2 - round(4 * scale), cy + round(16 * scale)))

        # Back Layer 2: 360-degree star-petal radiance halo BEHIND the real lotus
        halo_strength = 0.58
        if p > 0.20:
            hp = min(1.0, (p - 0.20) / 0.65)
            h_ease = 1.0 - (1.0 - hp) ** 2.5
            alpha_mul = halo_strength * h_ease
            self._blit_glow(canvas, cx, cy, max(8, round(120 * scale * h_ease)),
                            max(8, round(115 * scale * h_ease)), (255, 224, 238), round(155 * alpha_mul))
            p_back = self.art["title_petal_back"]
            p_front = self.art["title_petal_front"]

            def blit_ray(src, deg, length, r_off, op):
                length = max(10, length)
                pw = max(5, round(src.get_width() * length / max(1, src.get_height())))
                im = _apply_alpha(pygame.transform.smoothscale(src, (pw, length)), op)
                rot = pygame.transform.rotozoom(im, -deg, 1.0)
                rad = math.radians(deg - 90.0)
                px = round(cx + math.cos(rad) * (r_off + length * 0.42))
                py = round(cy + math.sin(rad) * (r_off + length * 0.42))
                canvas.blit(rot, rot.get_rect(center=(px, py)))

            for i in range(12):
                blit_ray(p_back, i * 30.0 + 15.0, round(74 * scale * h_ease), 16 * scale, 0.58 * alpha_mul)
            for i in range(8):
                blit_ray(p_front, i * 45.0, round(62 * scale * h_ease), 12 * scale, 0.72 * alpha_mul)

            if hp > 0.35:
                ea = min(1.0, (hp - 0.35) / 0.5) * 0.46 * halo_strength
                arc_r = round(106 * scale * (0.7 + 0.3 * h_ease))
                es = max(12, round(21 * scale))
                eye = _apply_alpha(self._scaled("title_eye", (es, es)), ea)
                for deg in (-62, -31, 0, 31, 62):
                    rad = math.radians(deg - 90.0)
                    ex = round(cx + math.cos(rad) * arc_r)
                    ey = round(cy + math.sin(rad) * arc_r * 0.88)
                    canvas.blit(eye, eye.get_rect(center=(ex, ey)))

        # Foreground Hero: Real 5-piece blooming lotus flower
        self._blit_glow(canvas, cx, cy, max(8, round(68 * scale)), max(8, round(56 * scale)), (255, 245, 250), 175)

        def place_part(role: str, dx: float, dy: float, angle: float, sc: float, flip_x: bool = False):
            src = self.art[role]
            if flip_x:
                src = pygame.transform.flip(src, True, False)
            nw = max(6, round(src.get_width() * sc * scale))
            nh = max(6, round(src.get_height() * sc * scale))
            s = pygame.transform.smoothscale(src, (nw, nh))
            rot = pygame.transform.rotozoom(s, -angle, 1.0)
            canvas.blit(rot, rot.get_rect(center=(round(cx + dx * scale), round(cy + dy * scale))))

        # 1. Back crown petals
        place_part("lotus_petal_front", 0, -24 - 8 * ease, 180, 0.72 + 0.16 * ease)
        place_part("lotus_petal_front", -(10 + 18 * ease), -18 - 6 * ease, 180 - (8 + 26 * ease), 0.70 + 0.16 * ease)
        place_part("lotus_petal_front", +(10 + 18 * ease), -18 - 6 * ease, 180 + (8 + 26 * ease), 0.70 + 0.16 * ease, flip_x=True)
        place_part("lotus_petal_cup", 0, -14 - 4 * ease, 0, 0.85 + 0.18 * ease)
        # 2. Outer wide sweeping wings
        place_part("lotus_petal_wide", -(18 + 34 * ease), 4 + 4 * ease, -(28 - 22 * ease), 0.62 + 0.34 * ease, flip_x=True)
        place_part("lotus_petal_wide", +(18 + 34 * ease), 4 + 4 * ease, +(28 - 22 * ease), 0.62 + 0.34 * ease, flip_x=False)
        # 3. Iridescent lotus seed pod
        place_part("lotus_pod", 0, -4 - 4 * ease, -6 * ease, 0.62 + 0.30 * ease)
        # 4. Mid hugging petals
        place_part("lotus_petal_side", -(14 + 26 * ease), 2 + 6 * ease, -(12 + 24 * ease), 0.74 + 0.24 * ease, flip_x=False)
        place_part("lotus_petal_side", +(14 + 26 * ease), 2 + 6 * ease, +(12 + 24 * ease), 0.74 + 0.24 * ease, flip_x=True)
        # 5. Front cradling pair + lower lip
        f_spread = 6 + 22 * ease
        f_ang = 12 + 44 * ease
        place_part("lotus_petal_front", -f_spread, 14 + 8 * ease, 180 - f_ang, 0.76 + 0.20 * ease, flip_x=False)
        place_part("lotus_petal_front", +f_spread, 14 + 8 * ease, 180 + f_ang, 0.76 + 0.20 * ease, flip_x=True)
        place_part("lotus_petal_cup", 0, 18 + 10 * ease, 180, 0.68 + 0.14 * ease)
        return canvas

    @lru_cache(maxsize=8)
    def _seal_medallion(self, char: str, diameter: int) -> pygame.Surface:
        """Sculpted sakura-porcelain medallion with Qin-Han Small Seal glyph (F1)."""
        sz = round(diameter * 1.7)
        surf = pygame.Surface((sz, sz), pygame.SRCALPHA)
        cx = cy = sz // 2
        self._blit_glow(surf, cx, cy, round(diameter * 0.72), round(diameter * 0.72), (255, 212, 232), 145)
        ring_sz = round(diameter * 1.24)
        ring = self._tinted("wrath_bkg", (ring_sz, ring_sz), (108, 162, 150), 72, opacity_pct=88)
        surf.blit(ring, ring.get_rect(center=(cx, cy)))
        disk = self._tinted("drum_face", (diameter, diameter), (255, 234, 243), 44)
        surf.blit(disk, disk.get_rect(center=(cx, cy)))
        rad = diameter // 2 - 2
        pygame.draw.circle(surf, (104, 158, 146, 240), (cx, cy), rad, 2)
        pygame.draw.circle(surf, (220, 128, 164, 210), (cx, cy), rad - 4, 1)
        self._blit_text(surf, char, (cx, cy + 1), round(diameter * 0.58), (72, 22, 46), role="seal", anchor="center")
        return surf

    @lru_cache(maxsize=24)
    def _ticket_parts(self, shrine_trad: str, title: str, subtitle: str,
                      serial_no: str, hovered: bool, w: int = 164, h: int = 134) -> tuple[pygame.Surface, pygame.Surface]:
        """Build locked T2 harmonious admission ticket: sakura Xuan main + pale celadon-ivory stub."""
        split_y = round(h * 0.65)
        main_h = split_y
        stub_h = h - split_y

        # T2 Main Ticket (主券)
        main_top = (255, 230, 242) if hovered else (252, 224, 236)
        main_bot = (255, 250, 252) if hovered else (255, 248, 251)
        main_im = _vertical_gradient((w, main_h), main_top, main_bot, 248)
        lat_m = _apply_alpha(self._cover("quatrefoil", (w, main_h)), 0.12)
        main_im.blit(lat_m, (0, 0))
        pygame.draw.rect(main_im, (214, 142, 174, 225), pygame.Rect(5, 6, w - 10, main_h - 8), 2)
        pygame.draw.rect(main_im, (146, 184, 174, 175), pygame.Rect(9, 10, w - 18, main_h - 16), 1)
        self._blit_text(main_im, f"· {shrine_trad} ·", (w // 2, 20), 13, (108, 60, 84), role="display")
        self._blit_text(main_im, title, (w // 2, 47), 27,
                        (176, 36, 82) if hovered else (54, 24, 42),
                        role="event_title", shadow_rgb=(255, 248, 251))
        self._blit_text(main_im, subtitle, (w // 2, 72), 12, (112, 76, 94), role="display")
        # Side perforation notches
        pygame.draw.circle(main_im, (0, 0, 0, 0), (0, main_h - 1), 5)
        pygame.draw.circle(main_im, (0, 0, 0, 0), (w - 1, main_h - 1), 5)
        main_im.blit(_scallop_mask(w, main_h, top_sc=True, bot_sc=False), (0, 0), special_flags=pygame.BLEND_RGBA_MULT)

        # T2 Detachable Stub (副 券: 88% warm ivory + 12% pale celadon)
        stub_im = _vertical_gradient((w, stub_h), (241, 247, 245), (229, 240, 236), 248)
        lat_s = _apply_alpha(self._cover("quatrefoil", (w, stub_h)), 0.08)
        stub_im.blit(lat_s, (0, 0))
        pygame.draw.line(stub_im, (214, 142, 174, 195), (5, 0), (5, stub_h - 6), 2)
        pygame.draw.line(stub_im, (214, 142, 174, 195), (w - 6, 0), (w - 6, stub_h - 6), 2)
        pygame.draw.line(stub_im, (146, 184, 174, 145), (9, 0), (9, stub_h - 8), 1)
        pygame.draw.line(stub_im, (146, 184, 174, 145), (w - 10, 0), (w - 10, stub_h - 8), 1)
        for px in range(10, w - 10, 9):
            pygame.draw.line(stub_im, (196, 142, 164, 225), (px, 2), (px + 4, 2), 1)
        self._blit_text(stub_im, "副 券", (16, 17), 15, (62, 104, 96), role="display", anchor="midleft")
        self._blit_text(stub_im, serial_no, (w - 14, 17), 11, (192, 52, 84), role="display", anchor="midright")
        self._blit_text(stub_im, "一人一票  撕下入局", (16, 35), 11, (114, 92, 104), role="display", anchor="midleft")
        pygame.draw.rect(stub_im, (106, 154, 142, 215), pygame.Rect(w - 32, 26, 19, 16), 1)
        self._blit_text(stub_im, "园", (w - 22, 34), 11, (106, 154, 142), role="seal")
        stub_im.blit(_scallop_mask(w, stub_h, top_sc=False, bot_sc=True), (0, 0), special_flags=pygame.BLEND_RGBA_MULT)
        return main_im, stub_im

    @lru_cache(maxsize=2)
    def _checked_stamp(self) -> pygame.Surface:
        st = pygame.Surface((82, 32), pygame.SRCALPHA)
        pygame.draw.rect(st, (202, 46, 76, 238), pygame.Rect(2, 2, 78, 28), width=2, border_radius=4)
        pygame.draw.rect(st, (202, 46, 76, 150), pygame.Rect(5, 5, 72, 22), width=1, border_radius=2)
        self._blit_text(st, "已验票", (41, 16), 15, (202, 46, 76), role="seal")
        return pygame.transform.rotozoom(st, 10.0, 1.0)

    def menu(self, modes, pointer):
        w, h = self.screen.get_size()
        if self._menu_entered_at is None:
            self._menu_entered_at = pygame.time.get_ticks()

        self.screen.blit(self._menu_backdrop((w, h)), (0, 0))

        # Refresh shrine & ticket hitboxes
        self._shrine_rects.clear()
        self._ticket_rects.clear()
        mode_lookup = {k: (lbl, desc) for k, lbl, desc in modes}
        for key, shrine_t, title, sub, ser, (sx, sy), (tx, ty) in SHRINE_TICKETS:
            if key not in mode_lookup:
                continue
            self._shrine_rects[key] = pygame.Rect(sx - 66, sy - 76, 132, 132)
            self._ticket_rects[key] = pygame.Rect(tx - 82, ty - 67, 164, 134)

        hovered_key = self.mode_hit(*pointer) if self._tear_mode is None else self._tear_mode

        # Soft pure-radial elliptical glows over the 4 bound shrines
        for key, shrine_t, title, sub, ser, (sx, sy), (tx, ty) in SHRINE_TICKETS:
            if key not in self._ticket_rects:
                continue
            if key == hovered_key:
                self._blit_glow(self.screen, sx, sy - 5, 108, 102, (255, 226, 238), 185)
                self._blit_glow(self.screen, sx, sy - 9, 68, 64, (255, 250, 252), 160)
            else:
                self._blit_glow(self.screen, sx, sy, 56, 50, (255, 225, 238), 72)

        # Opening 1.0s real 5-piece lotus bloom + flanking F1 Small Seal '岁' & '陵'
        if self._intro_override is not None:
            intro_p = max(0.0, min(1.0, self._intro_override))
        else:
            intro_p = min(1.0, max(0, pygame.time.get_ticks() - self._menu_entered_at) / LOTUS_INTRO_MS)
        step = min(24, round(intro_p * 24))

        self._blit_glow(self.screen, w // 2, 162, 315, 130, (255, 240, 246), 185)
        lotus = self._lotus_frame(step, 72)
        self.screen.blit(lotus, (w // 2 - lotus.get_width() // 2, 4))

        seal_l = self._seal_medallion("岁", 58)
        seal_r = self._seal_medallion("陵", 58)
        self.screen.blit(seal_l, seal_l.get_rect(center=(w // 2 - 118, 102)))
        self.screen.blit(seal_r, seal_r.get_rect(center=(w // 2 + 118, 102)))

        # Hero calligraphic title '岁  影  弈'
        self._blit_text(self.screen, "  ".join(GAME_TITLE), (w // 2, 212), 72,
                        (56, 24, 42), role="event_title", stroke_rgb=(255, 247, 250), stroke_w=3)
        self._blit_text(self.screen, "(  S U I  )     (  Y I N G  )     (  Y I  )", (w // 2, 258), 14,
                        (96, 48, 74), role="display", stroke_rgb=(255, 248, 251), stroke_w=1)

        # Tear-off progress for active clicked ticket (if any)
        tear_p = 0.0
        if self._tear_mode is not None:
            if self._tear_override is not None:
                tear_p = max(0.0, min(1.0, self._tear_override))
            else:
                tear_p = min(1.0, max(0, pygame.time.get_ticks() - self._tear_started) / TICKET_TEAR_MS)

        # Draw 4 Shrine Nameplates + 4 Bound T2 Admission Tickets
        for key, shrine_t, title, sub, ser, (sx, sy), (tx, ty) in SHRINE_TICKETS:
            if key not in self._ticket_rects:
                continue
            is_hov = key == hovered_key
            is_tearing = key == self._tear_mode

            # Shrine nameplate above pavilion roof
            seal_y = sy - 60 if shrine_t != "回望門" else sy - 54
            plate = _apply_alpha(self._scaled("horiz_plate", (98, 28)), 0.95 if is_hov else 0.88)
            self.screen.blit(plate, (sx - 49, seal_y - 14))
            self._blit_text(self.screen, shrine_t, (sx, seal_y - 1), 15,
                            (182, 42, 88) if is_hov else (56, 28, 46), role="display")

            # Ticket glow + shadow + Main & Detachable Stub
            lift = -6 if is_hov else 0
            if is_hov:
                self._blit_glow(self.screen, tx, ty - 14, 118, 92, (255, 198, 224), 175)

            main_im, stub_im = self._ticket_parts(shrine_t, title, sub, ser, is_hov, 164, 134)
            x0, y0 = tx - 82, ty + lift - 67
            split_y = main_im.get_height()

            # Soft drop shadow under main ticket
            sh = pygame.Surface((172, split_y + 8), pygame.SRCALPHA)
            pygame.draw.rect(sh, (78, 36, 58, 52), sh.get_rect(), border_radius=6)
            self.screen.blit(sh, (x0 - 3, y0 + 2))

            if is_tearing and tear_p > 0.08:
                m_torn = main_im.copy()
                m_torn.blit(_scallop_mask(164, split_y, top_sc=False, bot_sc=True), (0, 0),
                            special_flags=pygame.BLEND_RGBA_MULT)
                self.screen.blit(m_torn, (x0, y0))
            else:
                self.screen.blit(main_im, (x0, y0))

            # Detachable Stub (副 券) with 380ms tear-off tilt, drop & fade
            tp = max(0.0, (tear_p - 0.14) / 0.86) if is_tearing else 0.0
            stub_alpha = max(0.0, 1.0 - max(0.0, (tp - 0.45) / 0.55))
            if stub_alpha > 0.02:
                s_surf = stub_im
                if tp > 0.02:
                    s_surf = stub_im.copy()
                    s_surf.blit(_scallop_mask(164, stub_im.get_height(), top_sc=True, bot_sc=False),
                                (0, 0), special_flags=pygame.BLEND_RGBA_MULT)
                    s_surf = _apply_alpha(s_surf, stub_alpha)
                    s_surf = pygame.transform.rotozoom(s_surf, -tp * 16.0, 1.0)
                    sx_pos = x0 + round(tp * 14) + (164 - s_surf.get_width()) // 2
                    sy_pos = y0 + split_y + round(tp * 56) + (stub_im.get_height() - s_surf.get_height()) // 2
                    self.screen.blit(s_surf, (sx_pos, sy_pos))
                else:
                    self.screen.blit(s_surf, (x0, y0 + split_y))

            # Vermilion Small Seal '已验票' stamped onto seam on click!
            if is_tearing:
                stamp = self._checked_stamp()
                self.screen.blit(stamp, (x0 + 164 - 78, y0 + split_y - 26))

        # Top-Right Carved Porcelain '设置' & '退出'
        for rect, label in ((SETTINGS_RECT, "设 置"), (EXIT_RECT, "退 出")):
            hov = rect.collidepoint(pointer)
            if hov:
                self._blit_glow(self.screen, rect.centerx, rect.centery, rect.width // 2 + 10, 26, (244, 146, 186), 145)
            self.screen.blit(self._scaled("horiz_plate", rect.size), rect)
            self._blit_text(self.screen, label, (rect.centerx, rect.centery - 1), 18,
                            (176, 40, 86) if hov else (58, 28, 46), role="display")

        # Bottom-Center Admission Legend
        self._blit_glow(self.screen, w // 2, h - 26, 330, 24, (255, 240, 247), 175)
        self._blit_text(self.screen, "NO.001010123  /  岁陵游园入场券  /  点击票券检票撕副联入局",
                        (w // 2 - 28, h - 26), 14, (74, 38, 58), role="display", shadow_rgb=(255, 248, 252))
        st_rect = pygame.Rect(w // 2 + 206, h - 37, 62, 22)
        pygame.draw.rect(self.screen, (202, 54, 84), st_rect, width=2, border_radius=3)
        self._blit_text(self.screen, "已验票", st_rect.center, 13, (202, 54, 84), role="seal")

        return dict(self._ticket_rects)

    # ------------------------------------------------------------------
    # MATCH STAGE: Luminous Sky + D2 Dual-Portrait Parallax + Themed Bezel + Dual Wings
    # ------------------------------------------------------------------

    @staticmethod
    def _profile(level, pvp_mode: bool = False) -> dict:
        if pvp_mode or level is None:
            return DEFAULT_PROFILE
        return CHARACTER_PROFILES.get(level, DEFAULT_PROFILE)

    def board_palette(self, level, pvp_mode: bool = False):
        prof = self._profile(level, pvp_mode)
        weiqi = bool(prof["weiqi"])
        grid_rgb = (56, 52, 58) if weiqi else (102, 74, 88)
        coord_rgb = (84, 78, 86) if weiqi else (112, 82, 98)
        star_rgb = prof["star_col"]
        return grid_rgb, coord_rgb, star_rgb, weiqi

    @lru_cache(maxsize=16)
    def _match_stage_cached(self, size: tuple[int, int], level, pvp_mode: bool,
                            scene_id: int, portrait_id: int, large_id: int,
                            _scene_ref=None, _portrait_ref=None, _large_ref=None) -> pygame.Surface:
        w, h = size
        canvas = pygame.Surface(size).convert()
        canvas.blit(self._cover("match", size), (0, 0))
        canvas.blit(_apply_alpha(self._cover("dream_gradient", size), 0.36), (0, 0))
        if _scene_ref is not None:
            sc_scale = max(w / _scene_ref.get_width(), h / _scene_ref.get_height())
            sc_dims = (max(w, round(_scene_ref.get_width() * sc_scale)),
                       max(h, round(_scene_ref.get_height() * sc_scale)))
            sc_scaled = pygame.transform.smoothscale(_scene_ref, sc_dims)
            sc_crop = sc_scaled.subsurface(pygame.Rect((sc_dims[0] - w) // 2, (sc_dims[1] - h) // 2, w, h)).copy()
            sc_crop.set_alpha(36)
            canvas.blit(sc_crop, (0, 0))
        veil = pygame.Surface(size, pygame.SRCALPHA)
        veil.fill((252, 232, 240, 102))
        canvas.blit(veil, (0, 0))

        prof = self._profile(level, pvp_mode)
        la_scale, la_cx, la_cy, sm_cx, sm_y, sm_h = prof["d2"]

        if not pvp_mode and _large_ref is not None:
            # D2 Layer 1: Feathered upper-right large character illustration (龙影/意境与人物清晰可见)
            lw, lh = _large_ref.get_size()
            fit = la_scale / max(1, max(lw, lh))
            la_s = pygame.transform.smoothscale(_large_ref, (max(10, round(lw * fit)), max(10, round(lh * fit))))
            la_f = _apply_alpha(_feather_surface(la_s, fade_left=0.10, fade_bottom=0.20, radial_soft=0.28), 0.60)
            canvas.blit(la_f, la_f.get_rect(center=(la_cx, la_cy)))

        if not pvp_mode and _portrait_ref is not None:
            # Soft pearlescent separation aura behind crisp standing portrait
            p_cx = sm_cx if _large_ref is not None else 156
            self._blit_glow(canvas, p_cx, 408, 132, 224, (255, 246, 250), 205)
            # Crop top 80% (3/4 standing portrait) so head, face & signature attire are razor-crisp
            pw, ph = _portrait_ref.get_size()
            crop_h = max(10, round(ph * 0.80))
            sub = _portrait_ref.subsurface(pygame.Rect(0, 0, pw, crop_h)).copy()
            tw = max(10, round(pw * sm_h / crop_h))
            sm = pygame.transform.smoothscale(sub, (tw, sm_h))
            sm = _feather_surface(sm, fade_bottom=0.14)
            canvas.blit(sm, (p_cx - tw // 2, sm_y))
        elif pvp_mode:
            # PvP / Network mode: subtle Jieyuan lotus watermark & soft mist on left wing
            self._blit_glow(canvas, 172, 355, 135, 195, (255, 245, 250), 175)
            lotus = _apply_alpha(self._lotus_frame(24, 92), 0.85)
            canvas.blit(lotus, lotus.get_rect(center=(172, 340)))

        # Subtle drifting cloud bottom-right
        cl_r = _apply_alpha(self._scaled("cloud_right", (185, 92)), 0.40)
        canvas.blit(cl_r, (w - 205, h - 94))
        return canvas

    def match_background(self, level=None, pvp_mode: bool = False, art_tuple=(None, None, None)):
        scene, portrait, large = art_tuple
        bg = self._match_stage_cached(
            self.screen.get_size(), level, bool(pvp_mode),
            id(scene), id(portrait), id(large),
            scene, portrait, large,
        )
        self.screen.blit(bg, (0, 0))

    @lru_cache(maxsize=16)
    def _board_bezel_surface(self, size: tuple[int, int], bezel_outer: tuple[int, int, int],
                             bezel_inner: tuple[int, int, int]) -> pygame.Surface:
        bw, bh = size
        surf = pygame.Surface((bw + 20, bh + 20), pygame.SRCALPHA)
        pygame.draw.rect(surf, (250, 238, 243, 240), pygame.Rect(0, 0, bw + 20, bh + 20), border_radius=14)
        pygame.draw.rect(surf, (*bezel_outer, 245), pygame.Rect(0, 0, bw + 20, bh + 20), width=4, border_radius=14)
        pygame.draw.rect(surf, (*bezel_inner, 225), pygame.Rect(6, 6, bw + 8, bh + 8), width=2, border_radius=10)
        for (cx0, cy0, sx, sy) in ((4, 4, 1, 1), (bw + 15, 4, -1, 1),
                                   (4, bh + 15, 1, -1), (bw + 15, bh + 15, -1, -1)):
            pygame.draw.lines(surf, (*bezel_outer, 255), False,
                              [(cx0, cy0 + sy * 18), (cx0, cy0), (cx0 + sx * 18, cy0)], 3)
        return surf

    def board_frame(self, rect, level=None, pvp_mode: bool = False):
        prof = self._profile(level, pvp_mode)
        self._blit_glow(self.screen, rect.centerx, rect.centery,
                        rect.width // 2 + 28, rect.height // 2 + 28, prof["bezel_outer"], 74)
        bezel = self._board_bezel_surface(rect.size, prof["bezel_outer"], prof["bezel_inner"])
        self.screen.blit(bezel, (rect.x - 10, rect.y - 10))
        c_l = _apply_alpha(self._scaled("nice_cloud_left", (60, 46)), 0.72)
        c_r = _apply_alpha(self._scaled("nice_cloud_right", (60, 46)), 0.72)
        self.screen.blit(c_l, (rect.left - 34, rect.bottom - 28))
        self.screen.blit(c_r, (rect.right - 26, rect.top - 22))

    @lru_cache(maxsize=6)
    def _board_surface_cached(self, size: tuple[int, int], weiqi: bool) -> pygame.Surface:
        base = self._cover("board_surface", size).convert_alpha()
        tint_rgb = (251, 245, 248) if weiqi else (252, 238, 244)
        surface = _tint_surface(base, tint_rgb, 0.35 if not weiqi else 0.55)
        grain = self.art["grain"]
        grain_layer = pygame.Surface(size, pygame.SRCALPHA)
        for y in range(0, size[1], grain.get_height()):
            for x in range(0, size[0], grain.get_width()):
                grain_layer.blit(grain, (x, y))
        grain_layer.set_alpha(18)
        surface.blit(grain_layer, (0, 0))
        return surface.convert()

    def board_grain(self, rect, level=None, pvp_mode: bool = False):
        prof = self._profile(level, pvp_mode)
        self.screen.blit(self._board_surface_cached(rect.size, bool(prof["weiqi"])), rect)

    @lru_cache(maxsize=20)
    def _poetry_plaque_surface(self, level, pvp_mode: bool, width: int, height: int,
                               poem_lines: tuple[str, ...]) -> pygame.Surface:
        """Restrained, slim Xuan-paper poetry slip with subtle character corner accents,
        6x-SSAA painterly 1-to-1 character emblem on left, and Small Seal chop on right."""
        prof = self._profile(level, pvp_mode)
        pad = 12
        cw, ch = width + pad * 2, height + pad * 2
        card = pygame.Surface((cw, ch), pygame.SRCALPHA)
        x0, y0, x1, y1 = pad, pad, pad + width, pad + height
        inner_rect = pygame.Rect(x0, y0, width, height)

        # Subtle ambient drop shadow
        pygame.draw.rect(card, (68, 42, 54, 42), inner_rect.move(2, 3), border_radius=9)
        # Clean slim Xuan-paper body + crisp theme border
        pygame.draw.rect(card, (*prof["paper_rgb"], 240), inner_rect, border_radius=8)
        toast = self._tinted("common_toast_bg", (width, height), prof["paper_rgb"], 68, opacity_pct=30)
        card.blit(toast, (x0, y0))
        pygame.draw.rect(card, (*prof["border_rgb"], 236), inner_rect, width=2, border_radius=8)
        pygame.draw.rect(card, (*prof["trim_rgb"], 148), inner_rect.inflate(-8, -8), width=1, border_radius=5)

        # Restrained, non-distracting character-matched corner/edge accents
        tag = prof["tag"]
        bc = (*prof["border_rgb"], 242)
        tc = (*prof["trim_rgb"], 210)
        if tag == "chongyue":
            for (px, py, sx, sy) in ((x0 + 3, y0 + 3, 1, 1), (x1 - 4, y0 + 3, -1, 1),
                                     (x0 + 3, y1 - 4, 1, -1), (x1 - 4, y1 - 4, -1, -1)):
                pygame.draw.lines(card, bc, False, [(px, py + sy * 11), (px, py), (px + sx * 11, py)], 2)
                pygame.draw.lines(card, tc, False, [(px + sx * 4, py + sy * 8), (px + sx * 4, py + sy * 4),
                                                    (px + sx * 8, py + sy * 4)], 1)
        elif tag == "nian":
            pygame.draw.line(card, bc, (x0 + 5, y0 + 10), (x0 + 5, y1 - 10), 2)
            pygame.draw.line(card, bc, (x1 - 6, y0 + 10), (x1 - 6, y1 - 10), 2)
            for (dx, dy) in ((x0 + 11, y0 + 1), (x1 - 11, y0 + 1), (x0 + 11, y1 - 2), (x1 - 11, y1 - 2)):
                pygame.draw.polygon(card, bc, [(dx, dy - 3), (dx + 3, dy), (dx, dy + 3), (dx - 3, dy)])
        elif tag == "ink":
            pygame.draw.rect(card, bc, pygame.Rect(x0 - 2, y0 + 4, 6, height - 8), border_radius=2)
            pygame.draw.rect(card, bc, pygame.Rect(x1 - 4, y0 + 4, 6, height - 8), border_radius=2)
            for ex in (x0 + 1, x1 - 1):
                pygame.draw.circle(card, tc, (ex, y0 + 4), 3)
                pygame.draw.circle(card, tc, (ex, y1 - 4), 3)
        elif tag == "shu":
            pygame.draw.line(card, (198, 174, 96, 195), (x0 + 14, y0 + 4), (x1 - 14, y0 + 4), 1)
            pygame.draw.line(card, bc, (x0 + 14, y1 - 4), (x1 - 14, y1 - 4), 2)
            for wx in range(x0 + 68, x1 - 56, 26):
                pygame.draw.arc(card, tc, pygame.Rect(wx, y1 - 9, 22, 8), 0.15, math.pi - 0.15, 1)
        elif tag == "wang":
            for (hx, hy) in ((x0 + 9, y0 + 9), (x1 - 10, y0 + 9), (x0 + 9, y1 - 10), (x1 - 10, y1 - 10)):
                pygame.draw.circle(card, bc, (hx, hy), 2)
        elif tag == "jun":
            for (hx, hy) in ((x0 + 10, y0 + 10), (x1 - 11, y0 + 10), (x0 + 10, y1 - 11), (x1 - 11, y1 - 11)):
                pygame.draw.circle(card, tc, (hx, hy), 3, 1)
        else:
            # yi / default: twin subtle rose & celadon diagonal corner ticks
            pygame.draw.lines(card, bc, False, [(x0 + 3, y0 + 12), (x0 + 3, y0 + 3), (x0 + 12, y0 + 3)], 2)
            pygame.draw.lines(card, tc, False, [(x1 - 12, y1 - 4), (x1 - 4, y1 - 4), (x1 - 4, y1 - 12)], 2)

        # 6x-SSAA painterly 1-to-1 character emblem on left
        emb_role = prof.get("emblem", "emblem_yi")
        if emb_role in self.art:
            es = 54
            emb = self._scaled(emb_role, (es, es))
            card.blit(emb, (x0 + 10, y0 + (height - es) // 2))

        # Theme-colored Small Seal square chop on right
        sx, sy = x1 - 24, y0 + height // 2
        self._draw_seal_chop(card, sx, sy, 14, prof["seal"], prof["chop_rgb"], 19)

        # Classical poem lines in LongCang brush script
        text_x = x0 + 68
        for i, line in enumerate(poem_lines[:2]):
            self._blit_text(card, line, (text_x, y0 + height // 2 - 11 + i * 22), 19,
                            prof["ink_rgb"], role="boss_name", anchor="midleft", max_width=width - 112)
        return card

    def draw_match_wings(self, level, mode, status, status_danger, visible_skills,
                         active_skill, timer, debug_mode, pointer) -> dict:
        """Render Left Wing (Boss Header + Poetry Plaque) and Right Wing (M4-A Porcelain Skills)."""
        pvp_mode = mode in {"pvp", "net"}
        prof = self._profile(level, pvp_mode)
        w, h = self.screen.get_size()

        # ---------------- LEFT WING: Boss Header + Restrained Poetry Plaque ----------------
        hx, hy = 22, 18
        self._blit_glow(self.screen, hx + 68, hy + 42, 126, 62, (255, 246, 250), 220)
        if pvp_mode:
            ordinal = "本 地 双 人" if mode == "pvp" else "网 络 对 战"
            boss_name = "黑白对弈"
            seal_char = "弈"
        else:
            ordinal = LEVEL_ORDINALS.get(level, "第 一 关")
            boss_name = self.ui.theme.characters.get(level, {}).get("name", prof["name"])
            if "·" in boss_name:
                boss_name = boss_name.split("·")[0].strip()
            seal_char = prof["seal"]

        self._blit_text(self.screen, ordinal, (hx, hy), 15, prof["name_rgb"], role="display",
                        anchor="topleft", stroke_rgb=(255, 248, 251), stroke_w=1)
        name_size = 60 if len(boss_name) <= 2 else (44 if len(boss_name) <= 4 else 36)
        name_rect = self._blit_text(self.screen, boss_name, (hx - 2, hy + 18), name_size, prof["name_rgb"],
                                    role="boss_name", anchor="topleft", stroke_rgb=(255, 248, 251),
                                    stroke_w=3, max_width=258)
        self._draw_seal_chop(self.screen, min(310, name_rect.right + 16), name_rect.centery + 2, 15,
                             seal_char, prof["chop_rgb"], 20)

        # Restrained slim poetry plaque at lower-left
        poems = tuple(BOSS_POEMS.get(level, prof["poem"])) if not pvp_mode else prof["poem"]
        plaque = self._poetry_plaque_surface(level, pvp_mode, 312, 66, poems)
        self.screen.blit(plaque, plaque.get_rect(center=(172, 652)))

        # ---------------- RIGHT WING (M4-A): Pause + Turn Ribbon + Porcelain Skill Plaques ----------------
        rcx = 1122
        # Top row: mode caption + carved porcelain Pause button
        mode_label = {"normal": "普通模式", "blitz": "快棋模式", "pvp": "本地双人", "net": "网络对战"}.get(mode, "")
        if mode_label:
            self._blit_text(self.screen, mode_label, (rcx - 128, 35), 15, (80, 124, 114),
                            role="display", anchor="midleft")
        p_hov = PAUSE_RECT.collidepoint(pointer)
        if p_hov:
            self._blit_glow(self.screen, PAUSE_RECT.centerx, PAUSE_RECT.centery, 60, 24, (244, 146, 186), 145)
        self.screen.blit(self._scaled("horiz_plate", PAUSE_RECT.size), PAUSE_RECT)
        self._blit_text(self.screen, "暂 停", (PAUSE_RECT.centerx, PAUSE_RECT.centery - 1), 15,
                        (176, 40, 86) if p_hov else (58, 28, 46), role="display")

        # Painterly pink-mint turn status ribbon (leave_notify_bg)
        rib = self._scaled("leave_notify_bg", (278, 66))
        self.screen.blit(rib, (rcx - 139, 64))
        status_rgb = (188, 38, 76) if status_danger else (54, 24, 42)
        self._blit_text(self.screen, status, (rcx - 4, 96), 29, status_rgb,
                        role="event_title", shadow_rgb=(255, 248, 251), max_width=242)

        # Boss passive tip (soft luminous glow backing, no harsh box)
        tip_text = "" if pvp_mode else SKILL_TIPS.get(level, "").replace("技能：", "")
        if tip_text:
            self._blit_glow(self.screen, rcx, 148, 138, 18, (255, 244, 249), 185)
            self._blit_text(self.screen, tip_text, (rcx, 148), 14, (86, 48, 68),
                            role="body", max_width=272)

        self._blit_text(self.screen, "— 弈 技 符 牌 —", (rcx, 184), 15, (112, 74, 94), role="display")

        # Dynamic M4-A horizontal carved sakura-porcelain skill plaques (scales smoothly 1..6 skills)
        button_rects = {}
        n_sk = len(visible_skills)
        if n_sk == 0:
            self._blit_glow(self.screen, rcx, 258, 118, 26, (255, 244, 249), 165)
            self._blit_text(self.screen, "暂无可用技能", (rcx, 258), 18, (112, 78, 96), role="body")
        else:
            if n_sk <= 4:
                plaque_h, step_y, start_y = 70, 84, 240
                name_sz, sub_sz, med_sz = 26, 12, 36
            elif n_sk == 5:
                plaque_h, step_y, start_y = 62, 72, 234
                name_sz, sub_sz, med_sz = 24, 11, 34
            else:
                plaque_h, step_y, start_y = 54, 62, 228
                name_sz, sub_sz, med_sz = 22, 11, 30
            if timer is not None and n_sk >= 5:
                plaque_h = min(plaque_h, 54)
                step_y = min(step_y, 60)
                start_y = 224

            w_p = 264
            for idx, (skill, sname, count) in enumerate(visible_skills):
                sy = start_y + idx * step_y
                rect = pygame.Rect(rcx - w_p // 2, sy - plaque_h // 2, w_p, plaque_h)
                button_rects[skill] = rect
                sel = (skill == active_skill) or rect.collidepoint(pointer)
                if sel:
                    self._blit_glow(self.screen, rcx, sy, 150, plaque_h // 2 + 14, (246, 142, 184), 175)
                plate = self._scaled("horiz_plate", (w_p, plaque_h))
                self.screen.blit(plate, rect)
                med = self._tinted("drum_face", (med_sz, med_sz),
                                   (248, 212, 226) if sel else (232, 245, 240), 42)
                self.screen.blit(med, med.get_rect(center=(rcx + 80, sy)))

                spaced_name = " ".join(sname) if len(sname) == 2 else sname
                self._blit_text(self.screen, spaced_name, (rcx - 76, sy - 8), name_sz,
                                (178, 42, 88) if sel else (54, 26, 44),
                                role="event_title", anchor="midleft")
                sdesc = SKILL_SUBTITLES.get(skill, "")
                if sdesc:
                    self._blit_text(self.screen, sdesc, (rcx - 74, sy + 14), sub_sz,
                                    (108, 76, 94), role="body", anchor="midleft")
                self._blit_text(self.screen, f"{count:02}", (rcx + 80, sy), 15,
                                (172, 42, 86) if sel else (62, 108, 98), role="number", bold=True)

        # Blitz Countdown Bar (clean sakura-celadon track nestled cleanly above footer)
        if timer is not None:
            remaining, limit = timer
            ratio = max(0.0, min(1.0, remaining / max(1, limit)))
            ty = 602
            self._blit_glow(self.screen, rcx, ty + 8, 134, 26, (255, 244, 249), 180)
            self._blit_text(self.screen, "落子倒计时", (rcx - 122, ty), 15, (92, 58, 76),
                            role="display", anchor="midleft")
            t_col = (202, 44, 78) if ratio <= 0.2 else (62, 114, 104)
            self._blit_text(self.screen, f"{remaining / 1000:.1f} s", (rcx + 122, ty), 19,
                            t_col, role="number", anchor="midright", bold=True)
            bar = pygame.Rect(rcx - 122, ty + 16, 244, 7)
            pygame.draw.rect(self.screen, (226, 198, 210), bar, border_radius=4)
            fill_w = max(0, round(bar.width * ratio))
            if fill_w > 0:
                pygame.draw.rect(self.screen, t_col, pygame.Rect(bar.x, bar.y, fill_w, bar.height), border_radius=4)

        # Footer hint
        self._blit_glow(self.screen, rcx, 660, 128, 22, (255, 244, 249), 155)
        hint = "点击交点落子  |  Esc 暂停"
        if debug_mode:
            hint += "  |  F7"
        self._blit_text(self.screen, hint, (rcx, 660), 13, (94, 62, 78), role="body")
        return button_rects

    # ------------------------------------------------------------------
    # P5 ENHANCED MODAL: Carved Sakura-Porcelain Cloud Window + Animated Intact Mountains
    # ------------------------------------------------------------------

    @lru_cache(maxsize=4)
    def _intact_mountains(self) -> tuple[pygame.Surface, pygame.Surface, pygame.Surface]:
        pink = _feather_surface(
            self._tinted("mtn_pink", (330, 260), (242, 168, 198), 25, opacity_pct=90),
            fade_bottom=0.22,
        )
        jade = _feather_surface(
            _apply_alpha(self._scaled("mtn_jade", (320, 256)), 0.92),
            fade_bottom=0.20,
        )
        ridge = _feather_surface(
            _apply_alpha(self._scaled("mtn_ridge", (420, 160)), 0.72),
            fade_bottom=0.25,
        )
        return pink, jade, ridge

    @lru_cache(maxsize=12)
    def _modal_frame_scaled(self, size: tuple[int, int]) -> pygame.Surface:
        return self._scaled("modal_frame", size)

    @lru_cache(maxsize=12)
    def _modal_watermark(self, size: tuple[int, int]) -> pygame.Surface:
        lat = self._cover("quatrefoil", size)
        return _apply_alpha(_feather_surface(lat, radial_soft=0.35), 0.085)

    def paper(self, rect):
        """Render small porcelain input fields cleanly OR full P5 Porcelain Cloud Modal with animated mountains."""
        if rect.height <= 120 or rect.width <= 320:
            # Compact bright porcelain input field (e.g. Debug password box)
            pygame.draw.rect(self.screen, (255, 248, 251), rect, border_radius=6)
            pygame.draw.rect(self.screen, (214, 164, 186), rect, width=2, border_radius=6)
            pygame.draw.rect(self.screen, (108, 164, 152), pygame.Rect(rect.left + 2, rect.top + 6, 4, rect.height - 12), border_radius=2)
            return

        w, h = self.screen.get_size()
        t = pygame.time.get_ticks() / 1000.0
        mx = round(math.sin(t * 0.55) * 3.0)
        my = round(math.cos(t * 0.45) * 2.0)
        cx_drift = round(math.sin(t * 0.72) * 9.0)
        cy_drift = round(math.cos(t * 0.50) * 3.0)

        # Soft subtle warm-plum haze behind mountains so luminous porcelain pops cleanly
        veil = pygame.Surface((w, h), pygame.SRCALPHA)
        veil.fill((82, 42, 64, 52))
        self.screen.blit(veil, (0, 0))

        # 1. Flanking 100% intact official pink & blue-jade mountain peaks
        mtn_pink, mtn_jade, mtn_ridge = self._intact_mountains()
        self.screen.blit(mtn_ridge, (w - 430 - mx, 480 + my))
        self.screen.blit(mtn_pink, (38 + mx, 372 + my))
        self.screen.blit(mtn_jade, (w - 352 - mx, 366 - my))

        # 2. Rear drifting clouds flanking upper corners
        nice_l = _apply_alpha(self._scaled("nice_cloud_left", (156, 120)), 0.82)
        cl_r = _apply_alpha(self._scaled("cloud_right", (270, 136)), 0.84)
        self.screen.blit(nice_l, (118 + cx_drift, 74 + cy_drift))
        self.screen.blit(cl_r, (w - 384 - cx_drift, 64 - cy_drift))

        # 3. Carved Sakura-Porcelain Cloud Window inflated generously around modal content rect
        # (NO opaque white rectangle cushion over curved cloud corners — let PNG porcelain interior shine!)
        pad_x = max(86, round(rect.width * 0.165))
        pad_y = max(58, round(rect.height * 0.135))
        fw = min(w - 16, rect.width + pad_x * 2)
        fh = min(h - 10, rect.height + pad_y * 2)
        fx = max(8, min(w - fw - 8, rect.centerx - fw // 2))
        fy = max(5, min(h - fh - 5, rect.centery - fh // 2))

        self._blit_glow(self.screen, rect.centerx, rect.centery, fw // 2 + 24, fh // 2 + 20, (255, 206, 228), 145)
        self.screen.blit(self._modal_frame_scaled((fw, fh)), (fx, fy))

        # Faint quatrefoil inner lattice watermark safely inside the porcelain window
        wm_w, wm_h = max(40, rect.width - 56), max(40, rect.height - 56)
        self.screen.blit(self._modal_watermark((wm_w, wm_h)), (rect.x + 28, rect.y + 28))

        # 4. Foreground lower-outer corner drifting clouds (strictly outside modal controls!)
        cl_l = _apply_alpha(self._scaled("cloud_left", (236, 116)), 0.86)
        nice_r = _apply_alpha(self._scaled("nice_cloud_right", (148, 114)), 0.84)
        self.screen.blit(cl_l, (46 - cx_drift, h - 142 - cy_drift))
        self.screen.blit(nice_r, (w - 208 + cx_drift, h - 148 + cy_drift))

    # ------------------------------------------------------------------
    # Modal Controls, Buttons, Selectors & Banners
    # ------------------------------------------------------------------

    def announcement_plate(self, rect):
        self._blit_glow(self.screen, rect.centerx, rect.centery, rect.width // 2 + 18, rect.height // 2 + 12,
                        (255, 212, 232), 165)
        self.screen.blit(self._scaled("leave_notify_bg", rect.size), rect)

    def close(self, rect):
        hover = rect.collidepoint(self.ui.pointer())
        tint = (242, 168, 198) if hover else (248, 214, 228)
        disk = self._tinted("drum_face", rect.size, tint, 48 if hover else 38)
        self.screen.blit(disk, rect)
        glyph_sz = (max(10, rect.width - 20), max(10, rect.height - 20))
        icon = self._tinted("btn_close", glyph_sz, (176, 36, 82) if hover else (120, 48, 76), 92)
        self.screen.blit(icon, icon.get_rect(center=rect.center))

    def selector(self, rect, label, caption, selected):
        hover = rect.collidepoint(self.ui.pointer())
        if selected or hover:
            self._blit_glow(self.screen, rect.centerx, rect.centery, rect.width // 2 + 8, rect.height // 2 + 8,
                            (244, 146, 186), 140 if selected else 92)
        self.screen.blit(self._scaled("horiz_plate", rect.size), rect)
        dot_sz = max(14, min(18, rect.height - 28))
        dot_col = (224, 92, 138) if selected else (140, 182, 172)
        dot = self._tinted("drum_face", (dot_sz, dot_sz), dot_col, 75)
        self.screen.blit(dot, dot.get_rect(center=(rect.x + 48, rect.centery)))
        self._blit_text(self.screen, label, (rect.x + 62, rect.centery), 17,
                        (176, 40, 86) if selected else (64, 36, 52),
                        role="display", anchor="midleft", max_width=112)
        self._blit_text(self.screen, caption, (rect.right - 46, rect.centery), 13,
                        (88, 128, 118) if selected else (124, 88, 106),
                        role="body", anchor="midright", max_width=90)

    def action(self, rect, label, *, active=False, primary=False, size=None):
        stripped = label.strip()
        # Compact 1-char step / pagination controls (<, >, -, +) render as sculpted porcelain rings
        if len(stripped) == 1 or rect.width <= rect.height + 12:
            d = min(rect.width, rect.height)
            tint = (244, 184, 210) if active else (246, 226, 236)
            ring = self._tinted("drum_face", (d, d), tint, 48 if active else 38)
            self.screen.blit(ring, ring.get_rect(center=rect.center))
            pygame.draw.circle(self.screen, (206, 138, 170) if active else (218, 172, 194),
                               rect.center, d // 2 - 1, 1)
            self._blit_text(self.screen, stripped, (rect.centerx, rect.centery - 1), size or 16,
                            (176, 40, 86) if active else (68, 36, 54), role="number", bold=True)
            return

        if primary or active:
            self._blit_glow(self.screen, rect.centerx, rect.centery, rect.width // 2 + 10, rect.height // 2 + 10,
                            (242, 132, 174), 145 if primary else 105)
        self.screen.blit(self._scaled("horiz_plate", rect.size), rect)
        if primary or active:
            text_rgb = (178, 40, 86)
        else:
            text_rgb = (64, 34, 52)
        if stripped == "开启":
            text_rgb = (62, 124, 110)
        elif stripped == "关闭":
            text_rgb = (128, 86, 104)
        self._blit_text(self.screen, label, (rect.centerx, rect.centery - 1), size or 18,
                        text_rgb, role="display", max_width=rect.width - 28)
