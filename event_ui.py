"""Directly compose the supplied Jieyuan UI artwork for this game's screens."""

from functools import lru_cache

import pygame

from branding import GAME_TITLE

TYPE = {"title": 82, "action": 22, "note": 17}
MODE_SIZE = (314, 64)
MODE_GAP = 10
MODE_TOP = 258
SETTINGS_RECT = pygame.Rect(78, 576, 122, 36)
PAUSE_RECT = pygame.Rect(1067, 62, 122, 43)
BOARD_GRAIN_ALPHA = 48
PANEL_WASH_ALPHA = 76
FAN_ALPHA = 92
BUTTON_TINT = (111, 136, 123)
HOVER_DURATION_MS = 140
MENU_FRAME = pygame.Rect(38, 36, 1204, 648)
MENU_SCENE = pygame.Rect(421, 52, 804, 616)


class JieyuanUI:
    settings_rect = SETTINGS_RECT
    pause_rect = PAUSE_RECT

    def __init__(self, ui, art):
        self.ui = ui
        self.screen = ui.screen
        self.art = art
        self._hovered_mode = None
        self._hover_started = 0

    @lru_cache(maxsize=32)
    def _scaled(self, role, size):
        source = self.art[role]
        return source if source.get_size() == size else pygame.transform.smoothscale(source, size)

    def image(self, role, rect, *, align="center"):
        source = self.art[role]
        size = source.get_rect().fit(pygame.Rect((0, 0), rect.size)).size
        image = self._scaled(role, size)
        dest = image.get_rect(**{align: getattr(rect, align)})
        self.screen.blit(image, dest)

    @staticmethod
    def corners(rect, cut):
        x, y, r, b = rect.left, rect.top, rect.right - 1, rect.bottom - 1
        return [(x + cut, y), (r - cut, y), (r, y + cut), (r, b - cut),
                (r - cut, b), (x + cut, b), (x, b - cut), (x, y + cut)]

    @lru_cache(maxsize=12)
    def _panel(self, size):
        bounds = pygame.Rect((0, 0), size)
        surface = pygame.Surface(size, pygame.SRCALPHA)
        surface.fill(self.ui.c("panel"))
        surface.blit(self._scaled("night_paper", size), (0, 0))
        wash = pygame.Surface(size, pygame.SRCALPHA)
        wash.fill((*self.ui.c("background")[:3], PANEL_WASH_ALPHA))
        surface.blit(wash, (0, 0))
        fan = self._scaled("corner_fan", (94, 94)).copy()
        fan.set_alpha(FAN_ALPHA)
        surface.blit(fan, (size[0] - 107, 13))
        surface.blit(pygame.transform.flip(fan, True, True), (13, size[1] - 107))
        mask = pygame.Surface(size, pygame.SRCALPHA)
        pygame.draw.polygon(mask, (255, 255, 255, 255), self.corners(bounds, 16))
        surface.blit(mask, (0, 0), special_flags=pygame.BLEND_RGBA_MULT)
        pygame.draw.lines(surface, self.ui.c("trim"), True, self.corners(bounds, 16))
        pygame.draw.lines(surface, self.ui.c("line"), True, self.corners(bounds.inflate(-12, -12), 13))
        return surface

    def paper(self, rect):
        self.screen.blit(self._panel(rect.size), rect)

    def outline(self, rect, cut=11):
        pygame.draw.lines(self.screen, self.ui.c("trim"), True, self.corners(rect, cut))

    @lru_cache(maxsize=4)
    def _menu_art(self, size):
        source = self.art["zone_backdrop"]
        scale = max(size[0] / source.get_width(), size[1] / source.get_height())
        dimensions = (round(source.get_width() * scale), round(source.get_height() * scale))
        image = self._scaled("zone_backdrop", dimensions)
        crop = image.get_rect(center=(size[0] // 2, size[1] // 2))
        art = pygame.Surface(size, pygame.SRCALPHA)
        art.blit(image, crop)
        shade = pygame.Surface((1, size[1]), pygame.SRCALPHA)
        for y in range(size[1]):
            alpha = round(49 + 123 * max(0, (y / size[1] - .57) / .43))
            shade.set_at((0, y), (*self.ui.c("background")[:3], alpha))
        art.blit(pygame.transform.scale(shade, size), (0, 0))
        mask = pygame.Surface(size, pygame.SRCALPHA)
        pygame.draw.polygon(mask, (255, 255, 255, 255), self.corners(mask.get_rect(), 11))
        art.blit(mask, (0, 0), special_flags=pygame.BLEND_RGBA_MULT)
        return art

    def close(self, rect):
        pygame.draw.polygon(self.screen, self.ui.c("raised"), self.corners(rect, 8))
        self.image("close", rect.inflate(-12, -12))

    def selector(self, rect, label, caption, selected):
        self.image("frame_selected" if selected else "frame_normal",
                   pygame.Rect(rect.x, rect.y + 2, rect.height - 4, rect.height - 4))
        self.ui.text(label, (rect.x + rect.height + 9, rect.centery),
                     TYPE["action"], anchor="midleft", bold=selected, max_width=123)
        self.ui.text(caption, (rect.right - 10, rect.centery), TYPE["note"],
                     "muted", anchor="midright", max_width=103)

    def action_bounds(self, rect):
        fitted = self.art["paper_button"].get_rect().fit(rect)
        fitted.center = rect.center
        return fitted

    @lru_cache(maxsize=24)
    def _action_plate(self, size):
        plate = self._scaled("paper_button", size).copy()
        plate.fill(BUTTON_TINT, special_flags=pygame.BLEND_RGB_MULT)
        return plate

    @lru_cache(maxsize=24)
    def _action_light(self, size):
        light = self._scaled("selection_light", size).copy()
        light.set_alpha(148)
        return light

    def action(self, rect, label, *, active=False, primary=False, size=None):
        if rect.width <= 86:
            self._compact_action(rect, label, active=active, size=size)
            return
        rect = self.action_bounds(rect)
        self.screen.blit(self._action_plate(rect.size), rect)
        if active:
            clip = self.screen.get_clip()
            self.screen.set_clip(rect.clip(clip))
            source = self.art["selection_light"]
            height = round(rect.width * source.get_height() / source.get_width())
            state = self._action_light((rect.width, height))
            self.screen.blit(state, state.get_rect(bottomright=rect.bottomright))
            self.screen.set_clip(clip)
        label_pos = rect.center
        if primary and rect.width >= 115:
            icon = pygame.Rect(rect.x + 7, rect.y + 2, 19, rect.h - 4)
            self.image("confirm", icon)
            label_pos = (rect.centerx + 11, rect.centery)
        self.ui.text(label, label_pos, size or TYPE["action"], anchor="center",
                     bold=True, max_width=rect.width - 12)

    def wash_image(self, role, rect, opacity, *, align="center"):
        source = self.art[role]
        fitted = source.get_rect().fit(pygame.Rect((0, 0), rect.size))
        image = self._scaled(role, fitted.size).copy()
        image.set_alpha(opacity)
        self.screen.blit(image, image.get_rect(**{align: getattr(rect, align)}))

    def _compact_action(self, rect, label, *, active, size):
        frame = "frame_selected" if active else "frame_normal"
        if len(label.strip()) == 1 or rect.width <= rect.height + 6:
            box = pygame.Rect(0, 0, min(rect.width, rect.height), min(rect.width, rect.height))
            box.center = rect.center
            self.image(frame, box)
            self.ui.text(label, rect.center, size or TYPE["note"], anchor="center", bold=True)
        else:
            indicator = pygame.Rect(rect.left, rect.top, rect.height, rect.height)
            self.image(frame, indicator)
            self.ui.text(label, (indicator.right + 5, rect.centery), size or TYPE["note"],
                         "text", anchor="midleft", bold=active)

    @lru_cache(maxsize=4)
    def _grain(self, size):
        layer = pygame.Surface(size, pygame.SRCALPHA)
        grain = self.art["grain"]
        for y in range(0, size[1], grain.get_height()):
            for x in range(0, size[0], grain.get_width()):
                layer.blit(grain, (x, y))
        layer.set_alpha(BOARD_GRAIN_ALPHA)
        return layer

    def board_grain(self, rect):
        self.screen.blit(self._grain(rect.size), rect)

    def menu(self, modes, pointer):
        self.screen.fill(self.ui.c("background"))
        self.paper(MENU_FRAME)
        self.screen.blit(self._menu_art(MENU_SCENE.size), MENU_SCENE)
        self.outline(MENU_SCENE)
        self.ui.text(GAME_TITLE, (77, 84), TYPE["title"], role="event_title", bold=True)
        self.ui.text("技能五子棋", (83, 187), 20, "accent")
        self.ui.rule((78, 231), (392, 231), "trim")
        self.action(SETTINGS_RECT, "设置", active=SETTINGS_RECT.collidepoint(pointer), size=17)
        self.ui.text("Esc  退出", (391, SETTINGS_RECT.centery), 15, "muted", anchor="midright")
        rects = {
            key: pygame.Rect(78, MODE_TOP + index * (MODE_SIZE[1] + MODE_GAP), *MODE_SIZE)
            for index, (key, _, _) in enumerate(modes)
        }
        hovered = next((key for key, rect in rects.items() if rect.collidepoint(pointer)), None)
        now = pygame.time.get_ticks()
        if hovered != self._hovered_mode:
            self._hovered_mode = hovered
            self._hover_started = now
        progress = min(1, (now - self._hover_started) / HOVER_DURATION_MS)
        for key, label, detail in modes:
            rect = rects[key]
            active = key == hovered
            pygame.draw.polygon(self.screen, self.ui.c("hover" if active else "raised"), self.corners(rect, 8))
            if active:
                self.wash_image("selection_light", rect, round(110 + 75 * progress), align="bottomright")
            self.outline(rect, 8)
            self.ui.text(label, (rect.x + 17, rect.y + 9), TYPE["action"], bold=True)
            self.ui.text(detail, (rect.x + 17, rect.y + 37), TYPE["note"], "muted", max_width=272)
        return rects
