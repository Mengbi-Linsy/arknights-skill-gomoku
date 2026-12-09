"""Shared drawing components and the settings editor."""

from dataclasses import replace
from functools import lru_cache

import pygame

from debug_tools import DEBUG_ACCESS_CODE, DEBUG_LEVELS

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
    debug_rect = pygame.Rect(426, 543, 184, 30)
    debug_close_rect = pygame.Rect(852, 165, 38, 38)
    toggle_rect = pygame.Rect(884, 313, 73, 32)
    sliders = {
        "master": pygame.Rect(537, 192, 342, 28),
        "effects": pygame.Rect(537, 257, 342, 28),
    }
    previous_rect = pygame.Rect(851, 391, 43, 32)
    next_rect = pygame.Rect(910, 391, 43, 32)
    page_size = 4

    def __init__(self, settings, themes, debug_unlocked=False):
        self.draft = settings
        self.themes = themes
        self.dragging = None
        self.error = ""
        self.opened_at = pygame.time.get_ticks()
        self.page = list(themes).index(settings.skin) // self.page_size
        self.debug_unlocked = debug_unlocked
        self.debug_prompt_open = False
        self.debug_panel_open = False
        self.debug_password = ""
        self.debug_error = ""
        self.debug_level_index = next(
            (i for i, (level, _) in enumerate(DEBUG_LEVELS) if level.name == "LEVEL_TEST"), 0
        )
        self.debug_page = 0
        self.debug_levels_per_page = 12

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
        if self.debug_prompt_open:
            self._draw_debug_prompt(ui)

    def _draw_panel(self, ui):
        if self.debug_panel_open:
            self._draw_debug_panel(ui)
            return
        ui.panel(self.panel_rect)
        is_dreamcore = ui.theme.ui_style == "dreamcore"
        if ui.event_style and hasattr(ui.event_style, "chromatic_text"):
            t_rect = ui.event_style.chromatic_text("设  置" if is_dreamcore else "设置",
                                                   (322, 96), 37, role="event_title", bold=True, offset=1)
            if is_dreamcore:
                ui.event_style.modal_seal((t_rect.right + 18, t_rect.centery), "园")
        else:
            ui.text("设置", (322, 96), 37, role="event_title" if ui.event_style else "display",
                    bold=not ui.event_style)
        ui.button(self.close_rect, "×", size=24)
        if is_dreamcore:
            ui.event_style.divider((322, 151), (957, 151))
        else:
            ui.rule((322, 151), (957, 151), "line")

        for field, label, rect in (
            ("master", "主音量", self.sliders["master"]),
            ("effects", "音效音量", self.sliders["effects"]),
        ):
            value = getattr(self.draft, field)
            ui.text(label, (322, rect.centery), 22, role="display" if is_dreamcore else "body", anchor="midleft")
            start, end = rect.left, rect.right - 1
            knob = round(start + (end - start) * value)
            if is_dreamcore:
                track = pygame.Rect(start, rect.centery - 4, end - start, 8)
                pygame.draw.rect(ui.screen, (224, 194, 206), track, border_radius=4)
                fill_w = max(0, knob - start)
                if fill_w > 0:
                    pygame.draw.rect(ui.screen, (110, 164, 152), pygame.Rect(start, rect.centery - 4, fill_w, 8), border_radius=4)
                ui.event_style.slider_knob((knob, rect.centery))
            else:
                ui.rule((start, rect.centery), (end, rect.centery), "line", 5)
                ui.rule((start, rect.centery), (knob, rect.centery), "accent", 5)
                ui.diamond((knob, rect.centery), 10, "accent")
            ui.text(f"{value:.0%}", (958, rect.centery), 20, role="number", anchor="midright")

        ui.text("对局特效", (322, 327), 21, role="display" if is_dreamcore else "body", anchor="midleft")
        ui.text("预留", (427, 327), 15, "muted", anchor="midleft")
        selected = self.draft.match_effects
        ui.button(self.toggle_rect, "开启" if selected else "关闭", selected=selected, size=17)
        if is_dreamcore:
            ui.event_style.divider((322, 368), (957, 368))
        else:
            ui.rule((322, 368), (957, 368))
        ui.text("皮肤", (322, 405), 22, role="display" if is_dreamcore else "body", anchor="midleft")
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

        ui.text("本地开发工具", (322, self.debug_rect.centery), 15, "muted", anchor="midleft")
        ui.button(self.debug_rect, "打开 Debug 工具" if self.debug_unlocked else "输入密码",
                  selected=self.debug_unlocked, size=15)
        ui.button(self.cancel_rect, "取消")
        ui.button(self.apply_rect, "应用", primary=True)
        if self.error:
            ui.text(self.error, (322, 600), 17, "danger", anchor="midleft", max_width=335)

    def _draw_debug_panel(self, ui):
        ui.panel(self.panel_rect)
        ui.text("Debug 模式", (322, 96), 34, role="event_title" if ui.event_style else "display",
                bold=not ui.event_style)
        ui.button(self.close_rect, "×", size=24)
        ui.rule((322, 151), (957, 151))
        start = self.debug_page * self.debug_levels_per_page
        for index, (level, label) in enumerate(
                DEBUG_LEVELS[start:start + self.debug_levels_per_page], start):
            col, row = index % 3, (index - start) // 3
            rect = pygame.Rect(322 + col * 212, 179 + row * 43, 202, 36)
            ui.button(rect, label, selected=index == self.debug_level_index, size=16)
        page_count = (len(DEBUG_LEVELS) + self.debug_levels_per_page - 1) // self.debug_levels_per_page
        if page_count > 1:
            ui.text(f"{self.debug_page + 1} / {page_count}", (837, 443), 15,
                    "muted", "number", "midright")
            ui.button(self.previous_rect, "<", size=17)
            ui.button(self.next_rect, ">", size=17)
        ui.text("关卡列表仅用于本地测试", (322, 478), 16, "muted")
        ui.button(self.cancel_rect, "返回设置")
        ui.button(self.apply_rect, "进入所选关卡", primary=True, size=17)
        if self.debug_error:
            ui.text(self.debug_error, (322, 562), 15, "danger", max_width=460)

    def _draw_debug_prompt(self, ui):
        ui.tint(ui.screen.get_rect(), "background", 194)
        rect = pygame.Rect(350, 150, 580, 500)
        ui.panel(rect)
        ui.text("进入 Debug 模式", (390, 179), 31,
                role="event_title" if ui.event_style else "display", bold=not ui.event_style)
        ui.button(self.debug_close_rect, "×", size=24)
        ui.rule((390, 231), (890, 231))
        ui.text("输入六位数字密码", (390, 264), 18, "muted")
        field = pygame.Rect(390, 297, 500, 52)
        if ui.event_style:
            ui.panel(field)
        else:
            ui.panel(field, "raised")
        ui.text("*" * len(self.debug_password), (field.centerx, field.centery), 26,
                role="number", anchor="center")
        if self.debug_error:
            ui.text(self.debug_error, (390, 371), 16, "danger", max_width=480)
        ui.text("Debug 仅用于本地关卡与胜负测试", (390, 414), 15, "muted")
        ui.button(self.cancel_rect, "取消")
        ui.button(self.apply_rect, "确认", primary=True)

    def _adjust(self, x):
        rect = self.sliders[self.dragging]
        value = round(max(0.0, min(1.0, (x - rect.left) / (rect.width - 1))), 2)
        self.draft = replace(self.draft, **{self.dragging: value})

    def event(self, event):
        if self.debug_prompt_open:
            return self._debug_prompt_event(event)
        if self.debug_panel_open:
            return self._debug_panel_event(event)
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
            if self.debug_rect.collidepoint(pos):
                if self.debug_unlocked:
                    self.debug_panel_open = True
                    return "open_debug_panel"
                self.debug_prompt_open = True
                self.debug_error = ""
                return "debug_prompt"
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

    def _submit_debug_password(self):
        self.debug_prompt_open = False
        if self.debug_password == DEBUG_ACCESS_CODE:
            self.debug_unlocked = True
            self.debug_password = ""
            self.debug_panel_open = True
            return "debug_authenticated"
        self.debug_password = ""
        self.debug_error = "密码不正确"
        self.debug_prompt_open = True
        return None

    def _debug_prompt_event(self, event):
        if event.type == pygame.KEYDOWN:
            if event.key == pygame.K_ESCAPE:
                self.debug_prompt_open = False
                self.debug_password = ""
                return "debug_prompt_cancel"
            if event.key == pygame.K_BACKSPACE:
                self.debug_password = self.debug_password[:-1]
            elif event.key in (pygame.K_RETURN, pygame.K_KP_ENTER):
                return self._submit_debug_password()
            elif event.unicode.isdigit() and len(self.debug_password) < 6:
                self.debug_password += event.unicode
        elif event.type == pygame.TEXTINPUT:
            self.debug_password = "".join(filter(str.isdigit,
                                                 self.debug_password + event.text))[:6]
        elif event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
            if self.cancel_rect.collidepoint(event.pos) or self.debug_close_rect.collidepoint(event.pos):
                self.debug_prompt_open = False
                self.debug_password = ""
                return "debug_prompt_cancel"
            if self.apply_rect.collidepoint(event.pos):
                return self._submit_debug_password()
        return None

    def _debug_panel_event(self, event):
        if event.type == pygame.KEYDOWN and event.key == pygame.K_ESCAPE:
            self.debug_panel_open = False
            return "debug_close"
        if event.type != pygame.MOUSEBUTTONDOWN or event.button != 1:
            return None
        if self.close_rect.collidepoint(event.pos) or self.cancel_rect.collidepoint(event.pos):
            self.debug_panel_open = False
            return "debug_close"
        start = self.debug_page * self.debug_levels_per_page
        for index, _ in enumerate(DEBUG_LEVELS[start:start + self.debug_levels_per_page], start):
            col, row = index % 3, (index - start) // 3
            rect = pygame.Rect(322 + col * 212, 179 + row * 43, 202, 36)
            if rect.collidepoint(event.pos):
                self.debug_level_index = index
                return "debug_level_selected"
        page_count = (len(DEBUG_LEVELS) + self.debug_levels_per_page - 1) // self.debug_levels_per_page
        if page_count > 1 and self.previous_rect.collidepoint(event.pos):
            self.debug_page = (self.debug_page - 1) % page_count
        elif page_count > 1 and self.next_rect.collidepoint(event.pos):
            self.debug_page = (self.debug_page + 1) % page_count
        elif self.apply_rect.collidepoint(event.pos):
            self.debug_panel_open = False
            return "debug_start"
        return None

    @property
    def selected_debug_level(self):
        return DEBUG_LEVELS[self.debug_level_index][0]


class DebugPanel:
    """Overlay for choosing test stages and changing the result of the active game."""

    rect = pygame.Rect(279, 73, 722, 574)
    close_rect = pygame.Rect(941, 94, 38, 38)
    previous_rect = pygame.Rect(851, 439, 43, 32)
    next_rect = pygame.Rect(910, 439, 43, 32)
    page_size = 12
    actions = {
        "start": pygame.Rect(300, 578, 145, 44),
        "win": pygame.Rect(453, 578, 122, 44),
        "loss": pygame.Rect(583, 578, 122, 44),
        "close": pygame.Rect(713, 578, 125, 44),
        "disable": pygame.Rect(846, 578, 125, 44),
    }

    def __init__(self, current_level=None):
        self.level_index = next((i for i, (level, _) in enumerate(DEBUG_LEVELS)
                                 if level == current_level), 6)
        self.page = self.level_index // self.page_size

    @property
    def selected_level(self):
        return DEBUG_LEVELS[self.level_index][0]

    @property
    def pages(self):
        return (len(DEBUG_LEVELS) + self.page_size - 1) // self.page_size

    def draw(self, ui):
        ui.tint(ui.screen.get_rect(), "background", 190)
        ui.panel(self.rect)
        ui.text("Debug 测试工具", (322, 96), 34,
                role="event_title" if ui.event_style else "display", bold=not ui.event_style)
        ui.button(self.close_rect, "×", size=24)
        ui.rule((322, 151), (957, 151))
        start = self.page * self.page_size
        for index, (_, label) in enumerate(DEBUG_LEVELS[start:start + self.page_size], start):
            col, row = index % 3, (index - start) // 3
            bounds = pygame.Rect(322 + col * 212, 176 + row * 43, 202, 36)
            ui.button(bounds, label, selected=index == self.level_index, size=16)
        if self.pages > 1:
            ui.text(f"{self.page + 1} / {self.pages}", (837, 443), 15,
                    "muted", "number", "midright")
            ui.button(self.previous_rect, "<", size=17)
            ui.button(self.next_rect, ">", size=17)
        selected_name = DEBUG_LEVELS[self.level_index][1]
        ui.text(f"当前测试关：{selected_name}", (322, 500), 17, "muted")
        ui.rule((322, 530), (957, 530))
        for action, label, bounds in (
            ("start", "切换关卡", self.actions["start"]),
            ("win", "一键胜利", self.actions["win"]),
            ("loss", "一键失败", self.actions["loss"]),
            ("close", "关闭工具", self.actions["close"]),
            ("disable", "退出 Debug", self.actions["disable"]),
        ):
            ui.button(bounds, label, primary=action == "start", size=15)

    def event(self, event):
        if event.type == pygame.KEYDOWN:
            if event.key in (pygame.K_ESCAPE, pygame.K_F7):
                return "close"
            if event.key == pygame.K_RETURN:
                return "start"
        if event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
            if self.close_rect.collidepoint(event.pos):
                return "close"
            start = self.page * self.page_size
            for index, _ in enumerate(DEBUG_LEVELS[start:start + self.page_size], start):
                col, row = index % 3, (index - start) // 3
                bounds = pygame.Rect(322 + col * 212, 176 + row * 43, 202, 36)
                if bounds.collidepoint(event.pos):
                    self.level_index = index
                    return None
            if self.pages > 1 and self.previous_rect.collidepoint(event.pos):
                self.page = (self.page - 1) % self.pages
                return None
            if self.pages > 1 and self.next_rect.collidepoint(event.pos):
                self.page = (self.page + 1) % self.pages
                return None
            for action, bounds in self.actions.items():
                if bounds.collidepoint(event.pos):
                    return action
        return None
