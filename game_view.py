"""Route presentation and pointer coordinates without changing the game state."""

import sys
from pathlib import Path

import pygame

from constants import BOARD_SIZE, CELL_SIZE, HEIGHT, MARGIN, WIDTH, SOUND_EFFECT_VOLUME
from renderer import GameRenderer
from themed_renderer import ThemedRenderer
from ui_settings import ORIGINAL_SKIN
from ui_themes import THEME_ROOT, discover_themes
from ui_widgets import UI

ORIGINAL_RECT = pygame.Rect(210, 30, WIDTH, HEIGHT)
ORIGINAL_SETTINGS = pygame.Rect(1102, 72, 131, 42)


class GameView:
    def __init__(self, screen, viewport=None):
        self.window = screen
        self.viewport = viewport
        self.pointer = viewport.pointer if viewport else pygame.mouse.get_pos
        self.legacy = GameRenderer(pygame.Surface((WIDTH, HEIGHT)).convert(screen))
        self.legacy.pointer = lambda: self.local_position(self.pointer(), old=True)
        self.themes = discover_themes()
        if getattr(sys, "frozen", False):
            extra = discover_themes(Path(sys.executable).parent / "assets" / "skins")
            for key, theme in extra.items():
                self.themes.setdefault(key, theme)
            self.themes = dict(sorted(self.themes.items(), key=lambda pair: (pair[1].order, pair[0])))
        self._renderers = {ORIGINAL_SKIN: self.legacy}
        self.skin = ORIGINAL_SKIN
        self.mode = None
        self._debug_mode = False
        self._on_board = False
        self.fallback_undo = None
        self._effect_volume = SOUND_EFFECT_VOLUME
        self.legacy.get_board_skin_name = lambda: self.themes[self.skin].name

    def __getattr__(self, name):
        return getattr(self._renderers[self.skin], name)

    @property
    def old(self):
        return self.skin == ORIGINAL_SKIN

    @property
    def ui(self):
        if self.old:
            return self.original_chrome
        return self._renderers[self.skin].ui

    @property
    def original_chrome(self):
        if not hasattr(self, "_original_chrome"):
            self._original_chrome = UI(self.window, self.themes[ORIGINAL_SKIN])
            self._original_chrome.pointer = self.pointer
        return self._original_chrome

    def select(self, key):
        if key in self.themes and key not in self._renderers:
            try:
                self._renderers[key] = ThemedRenderer(self.window, self.legacy, self.themes[key])
                self._renderers[key].pointer = self.pointer
                self._renderers[key].ui.pointer = self.pointer
            except (OSError, pygame.error) as error:
                print(f"[皮肤] {self.themes[key].name}：{error}")
                del self.themes[key]
        self.skin = key if key in self._renderers else ORIGINAL_SKIN
        view = self._renderers[self.skin]
        view.debug_mode = self._debug_mode
        if not self.old:
            view.mode = self.mode
        return self.skin

    @property
    def menu_music_path(self):
        return self.themes[self.skin].menu_music

    @property
    def has_character_theme(self):
        return self.themes[self.skin].event_ui

    @property
    def debug_mode(self):
        return self._debug_mode

    @debug_mode.setter
    def debug_mode(self, enabled):
        self._debug_mode = bool(enabled)
        for view in getattr(self, "_renderers", {}).values():
            view.debug_mode = self._debug_mode

    def cycle(self, direction):
        keys = list(self.themes)
        self.select(keys[(keys.index(self.skin) + direction) % len(keys)])

    def local_position(self, pos, *, old=None):
        use_original = self.old if old is None else old
        if use_original:
            return pos[0] - ORIGINAL_RECT.x, pos[1] - ORIGINAL_RECT.y
        return pos

    def settings_hit(self, pos):
        return (ORIGINAL_SETTINGS if self.old else self._renderers[self.skin].settings_rect).collidepoint(pos)

    def exit_hit(self, pos):
        if self.old:
            return False
        rect = getattr(self._renderers[self.skin], "exit_rect", None)
        return rect is not None and rect.collidepoint(pos)

    def pause_hit(self, pos):
        return not self.old and self._renderers[self.skin].pause_rect.collidepoint(pos)

    def draw_main_menu(self):
        self._on_board = False
        self._renderers[self.skin].draw_main_menu()
        if self.old:
            self._composite_original()
            self.original_chrome.button(ORIGINAL_SETTINGS, "设置", icon="gear")

    def _composite_original(self):
        self.window.fill("#13171e")
        self.window.blit(self.legacy.screen, ORIGINAL_RECT)

    def draw_board(self, level, pvp_mode=False):
        self._on_board = True
        view = self._renderers[self.skin]
        if not self.old:
            view.mode = self.mode
        view.draw_board(level, pvp_mode)

    def draw_board_flash(self, surface, pos):
        view = self._renderers[self.skin]
        origin_x, origin_y = view.get_pixel_from_cell(0, 0)
        if self.old:
            view.screen.blit(surface, pos)
            return
        clip = view.screen.get_clip()
        size = BOARD_SIZE * CELL_SIZE
        half = CELL_SIZE // 2
        view.screen.set_clip(pygame.Rect(origin_x - half, origin_y - half, size, size))
        view.screen.blit(surface, (pos[0] + origin_x - MARGIN, pos[1] + origin_y - MARGIN))
        view.screen.set_clip(clip)

    def present(self):
        if self.old and self._on_board:
            self._composite_original()
        if self.viewport is not None:
            self.viewport.present()
        else:
            pygame.display.flip()

    def events(self):
        return self.viewport.events() if self.viewport else pygame.event.get()

    def set_effect_volume(self, volume):
        self._effect_volume = volume
        self.legacy.set_effect_volume(volume)
        if self.fallback_undo is not None:
            self.fallback_undo.set_volume(volume)

    def play_sound(self, name):
        if name == "undo" and not self.old and name not in self.legacy.sounds:
            if self.fallback_undo is None and pygame.mixer.get_init():
                path = THEME_ROOT / "shared" / "undo.wav"
                if path.is_file():
                    try:
                        self.fallback_undo = pygame.mixer.Sound(path)
                        self.fallback_undo.set_volume(self._effect_volume)
                    except (OSError, pygame.error) as error:
                        print(f"[音频] 悔棋：{error}")
            if self.fallback_undo is not None:
                try:
                    self.fallback_undo.play()
                except pygame.error:
                    pass
                return
        self.legacy.play_sound(name)

    def request_peer_address(self, prompt):
        """An empty submission or cancel keeps the existing host behavior."""
        ui = self.ui
        self.draw_main_menu()
        backdrop = self.window.copy()
        value = ""
        field = pygame.Rect(399, 310, 482, 52)
        host = pygame.Rect(399, 429, 226, 47)
        connect = pygame.Rect(641, 429, 240, 47)
        if ui.event_style:
            host = ui.event_style.action_bounds(host)
            connect = ui.event_style.action_bounds(connect)
        clock = pygame.time.Clock()
        pygame.key.start_text_input()
        pygame.key.set_text_input_rect(self.viewport.native_rect(field) if self.viewport else field)
        try:
            while True:
                self.window.blit(backdrop, (0, 0))
                ui.tint(self.window.get_rect(), "background", 190)
                self._draw_peer_address(ui, prompt, value, field, host, connect)
                self.present()
                for event in self.events():
                    if event.type == pygame.QUIT:
                        return None, True
                    if event.type == pygame.TEXTINPUT:
                        value = (value + event.text)[:100]
                    elif event.type == pygame.KEYDOWN:
                        if event.key == pygame.K_ESCAPE:
                            return None, False
                        if event.key in (pygame.K_RETURN, pygame.K_KP_ENTER):
                            return value, False
                        if event.key == pygame.K_BACKSPACE:
                            value = value[:-1]
                        if event.key == pygame.K_v and event.mod & pygame.KMOD_CTRL:
                            try:
                                if not pygame.scrap.get_init():
                                    pygame.scrap.init()
                                clipboard = pygame.scrap.get(pygame.SCRAP_TEXT)
                                if clipboard:
                                    value = (value + clipboard.rstrip(bytes([0])).decode("utf-8", errors="replace"))[:100]
                            except pygame.error:
                                pass
                    elif event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
                        if host.collidepoint(event.pos):
                            return "", False
                        if connect.collidepoint(event.pos):
                            return value, False
                clock.tick(60)
        finally:
            pygame.key.stop_text_input()

    def _draw_peer_address(self, ui, prompt, value, field, host, connect):
        ui.panel(pygame.Rect(363, 203, 554, 306))
        if ui.event_style and hasattr(ui.event_style, "chromatic_text"):
            ui.event_style.chromatic_text("网络对战", (399, 228), 36, role="event_title", bold=True, offset=1)
        else:
            ui.text("网络对战", (399, 228), 36, role="event_title" if ui.event_style else "display",
                    bold=not ui.event_style)
        ui.text(prompt, (399, 284), 19, "muted")
        ui.text("留空时创建主机", (399, 380), 17, "muted")
        ui.button(host, "创建主机")
        ui.button(connect, "连接", primary=True)
        if ui.event_style:
            if ui.theme.ui_style == "dreamcore":
                pygame.draw.rect(self.window, (255, 248, 251), field, border_radius=6)
                pygame.draw.rect(self.window, (214, 164, 186), field, width=2, border_radius=6)
                pygame.draw.rect(self.window, (108, 164, 152),
                                 pygame.Rect(field.left + 2, field.top + 6, 4, field.height - 12), border_radius=2)
            else:
                self.window.fill(ui.c("ink"), field)
        else:
            ui.panel(field, "raised")
        if value:
            ui.text(value, (414, field.centery), 20, role="number", anchor="midleft", max_width=444)
        else:
            ui.text("192.168.1.10:8888", (414, field.centery), 18, "muted", "number", "midleft")
