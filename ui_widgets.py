"""Shared drawing components and the settings editor."""

from dataclasses import replace
from functools import lru_cache

import pygame


class UI:
    def __init__(self, screen, theme):
        self.screen = screen
        self.theme = theme
        self.event_style = None
        self.pointer = pygame.mouse.get_pos

    def c(self, name):
        return self.theme.color(name)

    @lru_cache(maxsize=32)
    def font(self, role, size, bold=False):
        return self.theme.font(role, size, bold)

    def text(self, value, xy, size=20, color="text", role="body", anchor="topleft", bold=False, max_width=None):
        font = self.font(role, size, bold)
        if max_width is not None:
            shortened = value
            while shortened and font.size(value)[0] > max_width:
                shortened = shortened[:-1]
                value = shortened + "…"
        surface = font.render(value, True, self.c(color))
        rectangle = surface.get_rect(**{anchor: xy})
        self.screen.blit(surface, rectangle)
        return rectangle

    def wrap(self, value, xy, width, size=18, color="muted", max_lines=3):
        font = self.font("body", size)
        lines = []
        line = ""
        for char in value:
            if line and font.size(line + char)[0] > width:
                lines.append(line)
                line = ""
            line += char
        if line:
            lines.append(line)
        for index, line in enumerate(lines[:max_lines]):
            if index == max_lines - 1 and len(lines) > max_lines:
                line += "…"
            self.text(line, (xy[0], xy[1] + index * (font.get_linesize() + 3)), size, color, max_width=width)

    def tint(self, rect, color, opacity):
        overlay = pygame.Surface(rect.size, pygame.SRCALPHA)
        overlay.fill((*self.c(color)[:3], opacity))
        self.screen.blit(overlay, rect)

    def rule(self, a, b, color="line", width=1):
        pygame.draw.line(self.screen, self.c(color), a, b, width)

    def diamond(self, xy, radius=4, color="accent", outline=0):
        x, y = xy
        points = ((x, y - radius), (x + radius, y), (x, y + radius), (x - radius, y))
        pygame.draw.polygon(self.screen, self.c(color), points, outline)

    def corner(self, rect, reach=14, color="accent"):
        for x, y, sx, sy in (
            (rect.left, rect.top, 1, 1), (rect.right - 1, rect.top, -1, 1),
            (rect.left, rect.bottom - 1, 1, -1), (rect.right - 1, rect.bottom - 1, -1, -1),
        ):
            pygame.draw.lines(self.screen, self.c(color), False, (
                (x, y + sy * reach), (x, y), (x + sx * reach, y),
            ))

    def panel(self, rect, color="panel"):
        if self.event_style and color == "panel":
            self.event_style.paper(rect)
            return
        pygame.draw.rect(self.screen, self.c(color), rect)
        pygame.draw.rect(self.screen, self.c("line"), rect, 1)
        self.corner(rect)

    def button(self, rect, label, *, selected=False, primary=False, icon=None, hover=None, size=19):
        if hover is None:
            hover = rect.collidepoint(self.pointer())
        if self.event_style and label:
            if label == "×":
                self.event_style.close(rect)
            else:
                self.event_style.action(rect, label, active=hover or selected or primary,
                                        primary=primary, size=size)
            return
        fill = "accent" if primary else "hover" if hover or selected else "raised"
        border = "accent" if primary or hover or selected else "line"
        pygame.draw.rect(self.screen, self.c(fill), rect)
        pygame.draw.rect(self.screen, self.c(border), rect, 1)
        if selected:
            pygame.draw.rect(self.screen, self.c("accent"), (rect.left, rect.top, 3, rect.height))
        self.text(label, rect.center, size, "on_accent" if primary else "text",
                  anchor="center", bold=primary, max_width=rect.width - 14)
        if icon == "gear":
            self.gear((rect.left + 19, rect.centery))

    def gear(self, center):
        x, y = center
        for dx, dy in ((0, -1), (1, -1), (1, 0), (1, 1), (0, 1), (-1, 1), (-1, 0), (-1, -1)):
            self.rule((x + 6 * dx, y + 6 * dy), (x + 9 * dx, y + 9 * dy), "accent", 2)
        pygame.draw.circle(self.screen, self.c("accent"), center, 7, 1)
        pygame.draw.circle(self.screen, self.c("accent"), center, 2)


class SettingsEditor:
    """A single draft survives live theme previews until the user applies it."""

    panel_rect = pygame.Rect(279, 73, 722, 574)
    close_rect = pygame.Rect(941, 94, 38, 38)
    apply_rect = pygame.Rect(809, 578, 149, 44)
    cancel_rect = pygame.Rect(674, 578, 119, 44)
    toggle_rect = pygame.Rect(884, 313, 73, 32)
    sliders = {
        "master": pygame.Rect(537, 192, 342, 28),
        "effects": pygame.Rect(537, 257, 342, 28),
    }
    previous_rect = pygame.Rect(851, 391, 43, 32)
    next_rect = pygame.Rect(910, 391, 43, 32)
    page_size = 4

    def __init__(self, settings, themes):
        self.draft = settings
        self.themes = themes
        self.dragging = None
        self.error = ""
        self.opened_at = pygame.time.get_ticks()
        self.page = list(themes).index(settings.skin) // self.page_size

    @property
    def pages(self):
        return (len(self.themes) + self.page_size - 1) // self.page_size

    def choices(self):
        start = self.page * self.page_size
        for index, key in enumerate(list(self.themes)[start:start + self.page_size]):
            yield key, pygame.Rect(322 + (index % 2) * 322, 434 + (index // 2) * 57, 310, 48)

    def draw(self, ui):
        elapsed = pygame.time.get_ticks() - self.opened_at
        ui.tint(ui.screen.get_rect(), "background", min(186, 115 + elapsed))
        self._draw_panel(ui)

    def _draw_panel(self, ui):
        ui.panel(self.panel_rect)
        ui.text("设置", (322, 96), 37, role="event_title" if ui.event_style else "display",
                bold=not ui.event_style)
        ui.button(self.close_rect, "×", size=24)
        ui.rule((322, 151), (957, 151))

        for field, label, rect in (
            ("master", "主音量", self.sliders["master"]),
            ("effects", "音效音量", self.sliders["effects"]),
        ):
            value = getattr(self.draft, field)
            ui.text(label, (322, rect.centery), 22, anchor="midleft")
            start, end = rect.left, rect.right - 1
            knob = round(start + (end - start) * value)
            ui.rule((start, rect.centery), (end, rect.centery), "line", 5)
            ui.rule((start, rect.centery), (knob, rect.centery), "accent", 5)
            ui.diamond((knob, rect.centery), 10)
            ui.text(f"{value:.0%}", (958, rect.centery), 20, role="number", anchor="midright")

        ui.text("对局特效", (322, 327), 21, anchor="midleft")
        ui.text("预留", (427, 327), 15, "muted", anchor="midleft")
        selected = self.draft.match_effects
        ui.button(self.toggle_rect, "开启" if selected else "关闭", selected=selected, size=17)
        ui.rule((322, 368), (957, 368))
        ui.text("皮肤", (322, 405), 22, anchor="midleft")
        if self.pages > 1:
            ui.text(f"{self.page + 1} / {self.pages}", (837, 407), 15, "muted", "number", "midright")
            ui.button(self.previous_rect, "<", size=17)
            ui.button(self.next_rect, ">", size=17)
        for key, rect in self.choices():
            theme = self.themes[key]
            active = key == self.draft.skin
            if ui.event_style:
                ui.event_style.selector(rect, theme.name, theme.caption, active)
                continue
            ui.button(rect, "", selected=active)
            ui.diamond((rect.x + 20, rect.centery), 5, "accent" if active else "muted", 0 if active else 1)
            ui.text(theme.name, (rect.x + 35, rect.centery), 19, anchor="midleft", max_width=135)
            ui.text(theme.caption, (rect.right - 15, rect.centery), 15, "muted", anchor="midright", max_width=117)

        ui.button(self.cancel_rect, "取消")
        ui.button(self.apply_rect, "应用", primary=True)
        if self.error:
            ui.text(self.error, (322, 600), 17, "danger", anchor="midleft", max_width=335)

    def _adjust(self, x):
        rect = self.sliders[self.dragging]
        value = round(max(0.0, min(1.0, (x - rect.left) / (rect.width - 1))), 2)
        self.draft = replace(self.draft, **{self.dragging: value})

    def event(self, event):
        if event.type == pygame.KEYDOWN:
            if event.key == pygame.K_ESCAPE:
                return "cancel"
            if event.key in (pygame.K_RETURN, pygame.K_KP_ENTER):
                return "apply"
        elif event.type == pygame.MOUSEMOTION and self.dragging:
            self._adjust(event.pos[0])
        elif event.type == pygame.MOUSEBUTTONUP and event.button == 1:
            if self.dragging:
                self._adjust(event.pos[0])
            self.dragging = None
        elif event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
            pos = event.pos
            for field, rect in self.sliders.items():
                if rect.inflate(16, 0).collidepoint(pos):
                    self.dragging = field
                    self._adjust(pos[0])
                    return None
            if self.close_rect.collidepoint(pos) or self.cancel_rect.collidepoint(pos):
                return "cancel"
            if self.apply_rect.collidepoint(pos):
                return "apply"
            if self.toggle_rect.collidepoint(pos):
                self.draft = replace(self.draft, match_effects=not self.draft.match_effects)
            if self.pages > 1:
                if self.previous_rect.collidepoint(pos):
                    self.page = (self.page - 1) % self.pages
                if self.next_rect.collidepoint(pos):
                    self.page = (self.page + 1) % self.pages
            for key, rect in self.choices():
                if key != self.draft.skin and rect.collidepoint(pos):
                    self.draft = replace(self.draft, skin=key)
                    return "preview"
        return None
