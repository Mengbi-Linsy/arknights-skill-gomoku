"""The full-window renderer shared by all configured skins."""

from functools import lru_cache

import pygame

from branding import GAME_TITLE
from constants import (
    BLACK_PLAYER, BOARD_SIZE, BOSS_LOSE_LINES, BOSS_POEMS, BOSS_WIN_LINES,
    CELL_SIZE, GameState, IMAGE_PATHS, LevelType, MARGIN, PIECE_RADIUS, SKILL_TIPS,
    SkillType, WHITE_PLAYER, BLITZ_TIME_LIMIT, EMPTY,
)
from renderer import GameRenderer
from dreamcore_ui import DreamcoreJieyuanUI
from event_ui import JieyuanUI, PAUSE_RECT as EVENT_PAUSE_RECT, SETTINGS_RECT as EVENT_SETTINGS_RECT
from ui_themes import DREAMCORE_ART, EVENT_ART
from ui_widgets import UI

LEVEL_NAMES = {
    LevelType.LEVEL_1_CHONGYUE: ("重岳", "一"),
    LevelType.LEVEL_2_NIAN: ("年", "二"),
    LevelType.LEVEL_3_DUSK: ("夕", "三"),
    LevelType.LEVEL_4_SHU: ("黍", "四"),
    LevelType.LEVEL_5_WANG: ("望", "五"),
    LevelType.LEVEL_0_Doctor: ("博士", ""),
    LevelType.LEVEL_TEST: ("测试关", ""),
    LevelType.LEVEL_6_JIE: ("颉", "六"),
    LevelType.LEVEL_7_YI: ("易", "七"),
    LevelType.LEVEL_8_JI: ("绩", "八"),
    LevelType.LEVEL_9_JUN: ("均", "九"),
    LevelType.LEVEL_10_LING: ("令", "十"),
    LevelType.LEVEL_11_YU: ("余", "十一"),
}
MENU_MODES = (
    ("normal", "普通模式", "经典关卡闯关"),
    ("blitz", "快棋模式", "每手限时 5 秒"),
    ("pvp", "本地双人对战", "在同一台电脑交替落子"),
    ("net", "网络双人对战", "输入对方地址或创建主机"),
)

BOARD_ORIGIN = (105, 88)
BOARD_RECT = pygame.Rect(69, 52, 633, 633)
HUD_RECT = pygame.Rect(735, 52, 476, 633)
SETTINGS_RECT = pygame.Rect(415, 610, 100, 43)
PAUSE_ENTRY_RECT = pygame.Rect(1105, 68, 84, 35)


class ThemedRenderer(GameRenderer):
    def __init__(self, screen, legacy, theme):
        self.screen = screen
        self.ui = UI(screen, theme)
        self.images = legacy.images
        self.button_rects = {}
        self.pause_menu_rects = {}
        self._menu_button_rects = {}
        self.art = {}
        self.mode = None
        self.debug_mode = False
        self.pointer = pygame.mouse.get_pos
        self.timer = None
        opaque_roles = {"menu", "match", "board_surface", "panel_veil"}
        required_roles = DREAMCORE_ART if theme.ui_style == "dreamcore" else (EVENT_ART if theme.event_ui else frozenset())
        for key, path in theme.art.items():
            try:
                source = pygame.image.load(path)
                self.art[key] = source.convert_alpha() if theme.event_ui and key not in opaque_roles else source.convert()
            except (OSError, pygame.error) as error:
                if key == "menu" or key in required_roles:
                    raise
                print(f"[皮肤] {theme.name} {key}: {error}")
        if theme.ui_style == "dreamcore":
            self.event_ui = DreamcoreJieyuanUI(self.ui, self.art)
        elif theme.event_ui:
            self.event_ui = JieyuanUI(self.ui, self.art)
        else:
            self.event_ui = None
        self._is_dreamcore = theme.ui_style == "dreamcore"
        self._current_level = LevelType.LEVEL_1_CHONGYUE
        self.ui.event_style = self.event_ui

    @property
    def _board_origin(self):
        return self.event_ui.board_origin if self._is_dreamcore else BOARD_ORIGIN

    @property
    def _board_rect(self):
        return self.event_ui.board_rect if self._is_dreamcore else BOARD_RECT

    @property
    def settings_rect(self):
        return self.event_ui.settings_rect if self.event_ui else SETTINGS_RECT

    @property
    def exit_rect(self):
        return self.event_ui.exit_rect if self._is_dreamcore else None

    @property
    def pause_rect(self):
        return self.event_ui.action_bounds(self.event_ui.pause_rect) if self.event_ui else PAUSE_ENTRY_RECT

    def get_pixel_from_cell(self, row, col):
        origin = self._board_origin
        return origin[0] + col * CELL_SIZE, origin[1] + row * CELL_SIZE

    def get_cell_from_pos(self, mouse_x, mouse_y):
        origin = self._board_origin
        return super().get_cell_from_pos(
            mouse_x - origin[0] + MARGIN, mouse_y - origin[1] + MARGIN
        )

    def get_menu_click(self, mouse_x, mouse_y):
        if self._is_dreamcore:
            return self.event_ui.mode_hit(mouse_x, mouse_y)
        return super().get_menu_click(mouse_x, mouse_y)

    @lru_cache(maxsize=24)
    def _crop(self, key, width, height):
        source = self.art.get(key, self.art["menu"])
        scale = max(width / source.get_width(), height / source.get_height())
        size = tuple(max(target, round(length * scale)) for target, length in
                     zip((width, height), source.get_size()))
        scaled = pygame.transform.smoothscale(source, size)
        return scaled.subsurface(pygame.Rect((size[0] - width) // 2, (size[1] - height) // 2, width, height)).copy()

    def _image(self, key, rect):
        self.screen.blit(self._crop(key, *rect.size), rect)

    def _surround(self):
        ui = self.ui
        self.screen.fill(ui.c("background"))
        for y in (22, 702):
            ui.rule((40, y), (1240, y))
        for x in (40, 1240):
            ui.rule((x, 22), (x, 702))
        ui.corner(pygame.Rect(40, 22, 1201, 681), 22)
        for x in (49, 1231):
            for y in (31, 693):
                ui.diamond((x, y), 3)

    def _motif(self, rect):
        ui = self.ui
        motif = ui.theme.motif
        clip = self.screen.get_clip()
        self.screen.set_clip(rect)
        if motif == "lattice":
            for x in range(rect.left - 25, rect.right, 26):
                pygame.draw.lines(self.screen, ui.c("line"), False, [
                    (x, rect.bottom - 1), (x + 13, rect.top + 2),
                    (x + 26, rect.bottom - 1),
                ])
        elif motif == "grain":
            for offset in range(3, rect.height, 4):
                pygame.draw.lines(self.screen, ui.c("line"), False, [
                    (rect.left, rect.top + offset),
                    (rect.left + rect.width // 3, rect.top + offset - 2),
                    (rect.left + rect.width * 2 // 3, rect.top + offset + 1),
                    (rect.right, rect.top + offset - 1),
                ])
        else:
            for offset in range(0, rect.width, 19):
                ui.rule((rect.left + offset, rect.bottom), (rect.left + offset + rect.height, rect.top))
        self.screen.set_clip(clip)

    def draw_main_menu(self):
        if self.event_ui:
            self._menu_button_rects = self.event_ui.menu(MENU_MODES, self.pointer())
            return
        self._surround()
        ui = self.ui
        hero = pygame.Rect(550, 53, 661, 614)
        ui.panel(hero)
        photo = hero.inflate(-12, -12)
        self._image("menu", photo)
        shade = pygame.Surface((photo.w, 106), pygame.SRCALPHA)
        for y in range(shade.get_height()):
            pygame.draw.line(shade, (*ui.c("background")[:3], y * 2), (0, y), (photo.w, y))
        self.screen.blit(shade, (photo.left, photo.bottom - shade.get_height()))
        ui.corner(photo, 22)
        ui.text(ui.theme.caption or ui.theme.name, (hero.right - 27, hero.bottom - 32), 26,
                role="display", anchor="bottomright")

        ui.text("炎国岁家", (70, 76), 21, "accent", bold=True)
        ui.rule((70, 112), (515, 112))
        ui.text(GAME_TITLE, (66, 127), 78, role="display", bold=True)
        ui.text("技能五子棋", (72, 225), 23, "muted")
        self._motif(pygame.Rect(339, 226, 175, 17))
        self._menu_button_rects.clear()
        for index, (key, label, desc) in enumerate(MENU_MODES):
            rect = pygame.Rect(70, 276 + index * 77, 445, 64)
            hovered = rect.collidepoint(self.pointer())
            fill = "hover" if hovered else "raised" if index == 0 else "panel"
            ui.panel(rect, fill)
            ui.diamond((rect.x + 22, rect.centery), 5, "accent" if hovered or index == 0 else "muted")
            ui.text(label, (rect.x + 40, rect.y + 8), 23, bold=index == 0)
            ui.text(desc, (rect.x + 40, rect.y + 37), 16, "muted")
            self._chevron(rect.right - 24, rect.centery)
            self._menu_button_rects[key] = rect
        ui.rule((70, 591), (515, 591))
        ui.text("Esc  退出", (71, 631), 16, "muted", anchor="midleft")
        ui.button(SETTINGS_RECT, "设置", icon="gear")

    def _chevron(self, x, y):
        pygame.draw.lines(self.screen, self.ui.c("accent"), False, [(x - 4, y - 5), (x + 1, y), (x - 4, y + 5)], 2)

    def draw_board(self, level=LevelType.LEVEL_1_CHONGYUE, pvp_mode=False):
        ui = self.ui
        self.timer = None
        self._current_level = level
        if self._is_dreamcore:
            is_pvp = bool(pvp_mode or self.mode in {"pvp", "net"})
            art_tuple = (None, None, None) if is_pvp else self._original_level_art(level)
            self.event_ui.match_background(level, is_pvp, art_tuple)
            board_rect = self._board_rect
            self.event_ui.board_frame(board_rect, level, is_pvp)
            field = board_rect.inflate(-6, -6)
            self.event_ui.board_grain(field, level, is_pvp)
            grid_rgb, coord_rgb, star_rgb, _ = self.event_ui.board_palette(level, is_pvp)
            origin = self._board_origin
            top, bottom = origin[1], self.get_pixel_from_cell(14, 14)[1]
            left, right = origin[0], self.get_pixel_from_cell(14, 14)[0]
            coord_font = ui.font("number", 11)
            for index in range(BOARD_SIZE):
                x, y = self.get_pixel_from_cell(index, index)
                lw = 2 if index in (0, BOARD_SIZE - 1) else 1
                pygame.draw.line(self.screen, grid_rgb, (left, y), (right, y), lw)
                pygame.draw.line(self.screen, grid_rgb, (x, top), (x, bottom), lw)
                c_top = coord_font.render(f"{index + 1:02}", True, coord_rgb)
                self.screen.blit(c_top, c_top.get_rect(center=(x, top - 14)))
                c_left = coord_font.render(chr(65 + index), True, coord_rgb)
                self.screen.blit(c_left, c_left.get_rect(center=(left - 15, y)))
            for row, col in ((3, 3), (3, 11), (7, 7), (11, 3), (11, 11)):
                pygame.draw.circle(self.screen, star_rgb, self.get_pixel_from_cell(row, col), 4)
            return

        if self.event_ui:
            if hasattr(self.event_ui, "match_background"):
                self.event_ui.match_background()
            else:
                self.screen.fill(ui.c("ink"))
        else:
            self._surround()
        if self.event_ui:
            if hasattr(self.event_ui, "board_frame"):
                self.event_ui.board_frame(BOARD_RECT)
            else:
                pygame.draw.rect(self.screen, ui.c("panel"), BOARD_RECT)
                self.event_ui.outline(BOARD_RECT, 0)
        else:
            ui.panel(BOARD_RECT)
        field = BOARD_RECT.inflate(-10, -10)
        pygame.draw.rect(self.screen, ui.c("board"), field)
        if self.event_ui:
            self.event_ui.board_grain(field)
        else:
            self._draw_board_texture(field)
        pygame.draw.rect(self.screen, ui.c("grid"), field, 1)
        top, bottom = BOARD_ORIGIN[1], self.get_pixel_from_cell(14, 14)[1]
        left, right = BOARD_ORIGIN[0], self.get_pixel_from_cell(14, 14)[0]
        grid_color = ui.c("grid")
        for index in range(BOARD_SIZE):
            x, y = self.get_pixel_from_cell(index, index)
            pygame.draw.line(self.screen, grid_color, (left, y), (right, y))
            pygame.draw.line(self.screen, grid_color, (x, top), (x, bottom))
            ui.text(f"{index + 1:02}", (x, top - 15), 12, "grid", "number", "center")
            ui.text(chr(65 + index), (left - 16, y), 12, "grid", "number", "center")
        pygame.draw.rect(self.screen, grid_color, (left, top, right - left + 1, bottom - top + 1), 2)
        for row, col in ((3, 3), (3, 11), (7, 7), (11, 3), (11, 11)):
            pygame.draw.circle(self.screen, grid_color, self.get_pixel_from_cell(row, col), 4)

    @lru_cache(maxsize=1)
    def _board_texture(self, size):
        ui = self.ui
        texture = pygame.Surface(size, pygame.SRCALPHA)
        color = (*ui.c("grid")[:3], 19)
        width, height = size
        if ui.theme.motif == "grain":
            for y in range(4, height, 8):
                pygame.draw.lines(texture, color, False, [(0, y), (width // 3, y + y % 7), (width * 2 // 3, y - 3), (width, y + 1)])
        elif ui.theme.motif == "ink":
            for y in range(4, height, 11):
                for x in range(y % 23, width, 27):
                    pygame.draw.line(texture, color, (x, y), (x + 5, y - 1))
        else:
            for y in range(9, height, 18):
                for x in range(9 + y % 17, width, 18):
                    pygame.draw.circle(texture, color, (x, y), 1)
        return texture

    def _draw_board_texture(self, field):
        self.screen.blit(self._board_texture(field.size), field)

    @lru_cache(maxsize=12)
    def _stone(self, player, weiqi=False):
        size = (42, 42)
        tile = pygame.Surface(size, pygame.SRCALPHA)
        if weiqi:
            light = pygame.Color(86, 92, 98) if player == BLACK_PLAYER else pygame.Color(255, 255, 255)
            dark = pygame.Color(14, 16, 20) if player == BLACK_PLAYER else pygame.Color(206, 208, 216)
            rim = (10, 12, 16) if player == BLACK_PLAYER else (136, 138, 148)
        else:
            color = "black" if player == BLACK_PLAYER else "white"
            light = self.ui.c(color + "_light")
            dark = self.ui.c(color + "_dark")
            rim = (12, 18, 18) if player == BLACK_PLAYER else (136, 114, 126) if self._is_dreamcore else (101, 94, 78)
        shadow_col = (70, 40, 56, 76) if self._is_dreamcore else (27, 24, 15, 85)
        pygame.draw.circle(tile, shadow_col, (22, 24), PIECE_RADIUS)
        pygame.draw.circle(tile, dark, (21, 20), PIECE_RADIUS)
        pygame.draw.circle(tile, rim, (21, 20), PIECE_RADIUS, 1)
        for radius in range(PIECE_RADIUS - 2, 0, -1):
            weight = (PIECE_RADIUS - radius) / PIECE_RADIUS
            grad = dark.lerp(light, 0.28 + weight * 0.72)
            pygame.draw.circle(tile, grad, (20 - int(weight * 5), 19 - int(weight * 6)), radius)
        return tile

    def draw_piece(self, row, col, player):
        x, y = self.get_pixel_from_cell(row, col)
        weiqi = (self._is_dreamcore and self.mode not in {"pvp", "net"}
                 and self._current_level == LevelType.LEVEL_5_WANG)
        self.screen.blit(self._stone(player, weiqi), (x - 21, y - 20))

    def draw_seed(self, row, col):
        x, y = self.get_pixel_from_cell(row, col)
        if self._is_dreamcore:
            pygame.draw.circle(self.screen, (74, 125, 96), (x, y), 12)
            pygame.draw.circle(self.screen, (156, 208, 174), (x, y), 9)
            pygame.draw.circle(self.screen, (242, 214, 122), (x, y), 4)
            return
        pygame.draw.circle(self.screen, self.ui.c("grid"), (x, y), 12)
        self.ui.diamond((x, y), 8, "growth")
        self.ui.rule((x, y - 4), (x, y + 4), "grid")

    def draw_frozen(self, frozen_grid):
        for row, line in enumerate(frozen_grid):
            for col, frozen in enumerate(line):
                if frozen:
                    x, y = self.get_pixel_from_cell(row, col)
                    rect = pygame.Rect(x - 17, y - 17, 34, 34)
                    if self._is_dreamcore:
                        frost = pygame.Surface(rect.size, pygame.SRCALPHA)
                        pygame.draw.rect(frost, (152, 218, 224, 132), frost.get_rect(), border_radius=7)
                        pygame.draw.rect(frost, (86, 168, 180, 224), frost.get_rect(), width=2, border_radius=7)
                        self.screen.blit(frost, rect)
                        pygame.draw.circle(self.screen, (245, 253, 255), (x, y), 3)
                    else:
                        self.ui.tint(rect, "ice", 145)
                        self.ui.corner(rect, 8, "grid")
                        self.ui.diamond((x, y), 8, "grid", 1)

    def draw_skill_target_preview(self, skill, grid):
        cell = self.get_cell_from_pos(*self.pointer())
        if cell is None:
            return
        row, col = cell
        x, y = self.get_pixel_from_cell(row, col)
        bounds = self._board_rect.inflate(-14, -14) if self._is_dreamcore else BOARD_RECT.inflate(-18, -18)
        color = "danger"
        if skill == SkillType.BOMB:
            area = pygame.Rect(x - 60, y - 60, 120, 120)
        elif skill == SkillType.PUNCH:
            area = pygame.Rect(x - 20, bounds.top, 40, bounds.height)
        elif skill in (SkillType.FREEZE, SkillType.PLANT):
            area = pygame.Rect(x - 20, y - 20, 40, 40)
            if skill == SkillType.FREEZE:
                color = "ice"
            elif grid[row][col] == EMPTY:
                color = "growth"
        else:
            return
        area = area.clip(bounds)
        self.ui.tint(area, color, 107)
        self.ui.corner(area, 9, "grid")

    def draw_last_move_highlight(self, row, col):
        x, y = self.get_pixel_from_cell(row, col)
        if self._is_dreamcore:
            pygame.draw.circle(self.screen, (232, 76, 124), (x, y), 4)
            pygame.draw.circle(self.screen, (255, 244, 248), (x, y), 4, 1)
            return
        self.ui.corner(pygame.Rect(x - 19, y - 19, 39, 39), 6, "grid")
        self.ui.diamond((x, y), 4, "danger")

    def draw_win_highlight(self, cells):
        positions = [self.get_pixel_from_cell(row, col) for row, col in cells]
        if len(positions) > 1:
            pygame.draw.lines(self.screen, self.ui.c("danger"), False, positions, 4)
        for point in positions:
            pygame.draw.circle(self.screen, self.ui.c("accent"), point, 19, 2)

    def draw_timer(self, remaining_ms, limit_ms=BLITZ_TIME_LIMIT):
        self.timer = (remaining_ms, limit_ms)

    @lru_cache(maxsize=15)
    def _portrait(self, level, size):
        source = self.get_boss_image(level)
        if source is None:
            return None
        source = source.copy()
        source.set_alpha(255)
        crop = source.get_bounding_rect(min_alpha=12)
        if not crop.width or not crop.height:
            return None
        source = source.subsurface(crop)
        fitted = source.get_rect().fit(pygame.Rect(0, 0, *size))
        return pygame.transform.smoothscale(source, fitted.size)

    def _boss(self, level, area):
        portrait = self._portrait(level, area.size)
        if portrait is not None:
            self.screen.blit(portrait, portrait.get_rect(midbottom=area.midbottom))

    @lru_cache(maxsize=16)
    def _original_level_art(self, level):
        config = self.ui.theme.characters.get(level, {})

        def load(path, alpha=False):
            if path is None:
                return None
            try:
                image = pygame.image.load(path)
                return image.convert_alpha() if alpha else image.convert()
            except (OSError, pygame.error):
                return None

        scene = load(config.get("scene"))
        if scene is None:
            scene = self.get_bg_image(level)
        portrait = load(config.get("portrait"), alpha=True)
        if portrait is None:
            portrait = self.get_boss_image(level)
        if portrait is not None:
            bounds = portrait.get_bounding_rect(min_alpha=32)
            portrait = portrait.subsurface(bounds).copy() if bounds.width and bounds.height else None
            if portrait is not None:
                portrait.set_alpha(255)
        large = load(config.get("large"), alpha=True)
        if large is not None:
            bounds = large.get_bounding_rect(min_alpha=20)
            large = large.subsurface(bounds).copy() if bounds.width and bounds.height else None
        return scene, portrait, large

    @staticmethod
    def _cover_image(image, area_size):
        w, h = area_size
        factor = max(w / image.get_width(), h / image.get_height())
        scale_size = (max(w, round(image.get_width() * factor)), max(h, round(image.get_height() * factor)))
        return pygame.transform.smoothscale(image, scale_size)

    @lru_cache(maxsize=12)
    def _character_scene(self, level, size, banner):
        ui = self.ui
        area = pygame.Rect((0, 0), size)
        scene = pygame.Surface(size, pygame.SRCALPHA)
        scene.fill(ui.c("panel"))
        backdrop, portrait, large = self._original_level_art(level)
        if backdrop is not None:
            image = self._cover_image(backdrop, size)
            scene.blit(image, image.get_rect(center=area.center))
        else:
            stage = self.art.get("zone_backdrop")
            if stage is not None:
                cover = self._cover_image(stage, size)
                scene.blit(cover, cover.get_rect(center=area.center))
        grade = pygame.Surface(size, pygame.SRCALPHA)
        grade.fill((*ui.c("background")[:3], 84 if banner else 48))
        scene.blit(grade, (0, 0))

        if portrait is not None:
            composition = large or portrait
            shadow_height = round(area.height * (1.13 if banner else .96))
            shadow_width = round(shadow_height * composition.get_width() / composition.get_height())
            shadow_width = min(shadow_width, round(area.width * .86))
            shadow_height = round(shadow_width * composition.get_height() / composition.get_width())
            faded_art = pygame.transform.smoothscale(composition, (shadow_width, shadow_height)).copy()
            faded_art.set_alpha(77 if large is not None else 58)
            art_center = (round(area.width * (.75 if banner else .58)), round(area.height * .57))
            scene.blit(faded_art, faded_art.get_rect(center=art_center))

            decor_size = round(area.height * (.94 if banner else .68)) if ui.theme.ui_style == "dreamcore" else round(area.height * (.88 if banner else .63))
            ring = self.event_ui._scaled("portrait_ring", (decor_size, decor_size)).copy()
            ring.set_alpha(138 if ui.theme.ui_style == "dreamcore" else 75)
            ring_x = round(area.width * (.76 if banner else .54))
            scene.blit(ring, ring.get_rect(center=(ring_x, round(area.height * .57))))

            full_size = portrait.get_rect().fit(pygame.Rect(0, 0, area.width // 2, area.height - 12)).size
            full_figure = pygame.transform.smoothscale(portrait, full_size)
            full_figure.set_alpha(43)
            full_x = round(area.width * (.48 if banner else .22))
            scene.blit(full_figure, full_figure.get_rect(midbottom=(full_x, area.height - 6)))

            face_x, upper_height = self.ui.theme.characters.get(level, {}).get("crop", (.5, .52))
            face = round(portrait.get_width() * face_x)
            crop_height = round(portrait.get_height() * upper_height)
            display_height = round(area.height * (.94 if banner else .76))
            scale = display_height / crop_height
            upper_bound = min(portrait.get_width(), round((area.width * (.57 if banner else .93)) / scale))
            crop_left = max(0, min(face - upper_bound // 2, portrait.get_width() - upper_bound))
            crop = pygame.Rect(crop_left, 0, upper_bound, crop_height)
            upper = pygame.transform.smoothscale(portrait.subsurface(crop),
                                                 (round(upper_bound * scale), display_height))
            face_at = round(area.width * (.75 if banner else .57))
            upper_x = round(face_at - (face - crop_left) * scale)
            upper_y = area.height - upper.get_height() if banner else round(area.height * .105)
            # Feather the waist only. The source alpha still defines the face and costume.
            feather = pygame.Surface((1, display_height), pygame.SRCALPHA)
            fade_start = .86 if banner else .80
            for y in range(display_height):
                ratio = max(0, (y / display_height - fade_start) / (1 - fade_start))
                feather.set_at((0, y), (255, 255, 255, round(255 * (1 - ratio))))
            upper.blit(pygame.transform.scale(feather, upper.get_size()), (0, 0),
                       special_flags=pygame.BLEND_RGBA_MULT)
            scene.blit(upper, (upper_x, upper_y))

        shade = pygame.Surface((area.width if banner else 1, 1 if banner else area.height), pygame.SRCALPHA)
        if banner:
            for x in range(area.width):
                opacity = round(180 * max(0, 1 - x / (area.width * .60)))
                shade.set_at((x, 0), (*ui.c("background")[:3], opacity))
        else:
            for y in range(area.height):
                opacity = round(129 * max(0, (y / area.height - .68) / .32))
                shade.set_at((0, y), (*ui.c("background")[:3], opacity))
        scene.blit(pygame.transform.scale(shade, size), (0, 0))
        mask = pygame.Surface(size, pygame.SRCALPHA)
        pygame.draw.polygon(mask, (255, 255, 255, 255), self.event_ui.corners(area, 10))
        scene.blit(mask, (0, 0), special_flags=pygame.BLEND_RGBA_MULT)
        return scene

    def _show_character_scene(self, level, rect, *, banner=False):
        self.screen.blit(self._character_scene(level, rect.size, banner), rect)
        self.event_ui.outline(rect, 10)

    def draw_sidebar(self, game_state, current_player, bomb_count, freeze_count, undo_count,
                     active_skill, current_level=LevelType.LEVEL_1_CHONGYUE, game_over=False,
                     winner=EMPTY, shift_count=0, punch_count=0, plant_count=0):
        ui = self.ui
        mode = self.mode
        if self._is_dreamcore:
            status, _ = self._get_turn_status(game_state, current_player, active_skill, game_over, winner)
            order = (
                (SkillType.SHIFT, "移位", shift_count if current_level == LevelType.LEVEL_1_CHONGYUE else 0),
                (SkillType.PUNCH, "破阵", punch_count), (SkillType.BOMB, "炸弹", bomb_count),
                (SkillType.FREEZE, "冰冻", freeze_count), (SkillType.PLANT, "耕耘", plant_count),
                (SkillType.UNDO, "悔棋", undo_count),
            )
            visible = [(skill, name, count) for skill, name, count in order if count > 0]
            self.button_rects = self.event_ui.draw_match_wings(
                current_level, mode, status, game_state == GameState.SKILL_SELECT,
                visible, active_skill, self.timer, self.debug_mode, self.pointer(),
            )
            return
        if self.event_ui:
            self.event_ui.paper(HUD_RECT)
            image = pygame.Rect(750, 110, 446, 169)
            level = current_level if mode not in {"pvp", "net"} else None
            self._show_character_scene(level, image, banner=True)
        else:
            ui.panel(HUD_RECT)
            image = pygame.Rect(750, 115, 446, 151)
            self._image("match", image)
            ui.tint(image, "background", 119)
            ui.corner(image, 10)
        if mode not in {"pvp", "net"}:
            level_name, ordinal = LEVEL_NAMES.get(current_level, ("岁家", "一"))
            level_name = ui.theme.characters.get(current_level, {}).get("name", level_name)
            ui.text(f"第{ordinal}关" if ordinal else ("隐藏关" if current_level == LevelType.LEVEL_0_Doctor else "Debug 测试"),
                    (769, 139), 17, "accent")
            ui.text(level_name, (767, 165), 47, role="event_title" if self.event_ui else "display", bold=True)
            if not self.event_ui:
                self._boss(current_level, pygame.Rect(1007, 116, 177, 149))
        else:
            ui.text("本地双人" if mode == "pvp" else "网络双人", (769, 139), 17, "accent")
            ui.text("黑白对弈", (767, 165), 43, role="display", bold=True)
        mode_label = {"normal": "普通模式", "blitz": "快棋模式"}.get(mode)
        if mode_label:
            ui.text(mode_label, (757, 85), 18, "accent", anchor="midleft")
        if self.event_ui:
            pause = self.pause_rect
            self.event_ui.action(pause, "暂停", active=pause.collidepoint(self.pointer()), size=17)
        else:
            ui.button(PAUSE_ENTRY_RECT, "暂停", size=17)

        status, _ = self._get_turn_status(game_state, current_player, active_skill, game_over, winner)
        color = "danger" if game_state == GameState.SKILL_SELECT else "text"
        if not self.event_ui:
            ui.diamond((767, 293), 5)
        ui.text(status, (757 if self.event_ui else 781, 293), 23, color, anchor="midleft", bold=True)
        if mode not in {"pvp", "net"}:
            ui.wrap(SKILL_TIPS.get(current_level, ""), (757, 316), 433, 17, max_lines=2)
        ui.rule((756, 373), (1190, 373))
        ui.text("技能", (758, 393), 18, "accent", anchor="midleft")

        self.button_rects.clear()
        order = (
            (SkillType.SHIFT, "移位", shift_count if current_level == LevelType.LEVEL_1_CHONGYUE else 0),
            (SkillType.PUNCH, "破阵", punch_count), (SkillType.BOMB, "炸弹", bomb_count),
            (SkillType.FREEZE, "冰冻", freeze_count), (SkillType.PLANT, "耕耘", plant_count),
            (SkillType.UNDO, "悔棋", undo_count),
        )
        visible = [(skill, name, count) for skill, name, count in order if count > 0]
        for index, (skill, name, count) in enumerate(visible):
            rect = pygame.Rect(756 + (index % 2) * 222, 417 + (index // 2) * 49, 213, 42)
            if self.event_ui:
                rect = self.event_ui.action_bounds(rect)
            self.button_rects[skill] = rect
            if self.event_ui:
                self.event_ui.action(rect, f"{name}   {count:02}", active=skill == active_skill or
                                     rect.collidepoint(self.pointer()), size=19)
            else:
                ui.button(rect, "", selected=skill == active_skill)
                ui.text(name, (rect.left + 13, rect.centery), 20, anchor="midleft")
                ui.text(f"{count:02}", (rect.right - 13, rect.centery), 21, "accent", "number", "midright")
        if not visible:
            ui.text("暂无可用技能", (757, 430), 19, "muted")

        ui.rule((756, 578), (1190, 578))
        if self.timer:
            self._display_timer(*self.timer)
        else:
            ui.text("点击交点落子", (757, 612), 17, "muted", anchor="midleft")
            if mode not in {"pvp", "net"}:
                poems = BOSS_POEMS.get(current_level, [])
                for index, line in enumerate(poems[:2]):
                    ui.text(line, (1190, 605 + index * 24), 17, "accent", "display", "midright", max_width=305)
        ui.text("Esc  暂停", (757, 663), 15, "muted", anchor="midleft")
        if self.debug_mode:
            ui.text("F7  Debug", (1190, 663), 15, "accent", anchor="midright")
        if not self.event_ui:
            self._motif(pygame.Rect(1044, 654, 145, 13))

    def _display_timer(self, remaining, limit):
        ui = self.ui
        ratio = max(0, min(1, remaining / limit))
        ui.text("落子倒计时", (758, 608), 18, "muted", anchor="midleft")
        ui.text(f"{remaining / 1000:.1f} s", (1190, 608), 23,
                "danger" if ratio <= 0.2 else "accent", "number", "midright")
        bar = pygame.Rect(757, 628, 433, 5)
        pygame.draw.rect(self.screen, ui.c("line"), bar)
        bar.width = round(bar.width * ratio)
        pygame.draw.rect(self.screen, ui.c("danger" if ratio <= 0.2 else "accent"), bar)

    def _result(self, title, caption, dialogue, hint, level=None, tone="accent"):
        ui = self.ui
        ui.tint(self.screen.get_rect(), "background", 197)
        self._result_panel(title, caption, dialogue, hint, level, tone)

    def _result_panel(self, title, caption, dialogue, hint, level, tone):
        ui = self.ui
        rect = pygame.Rect(234, 139, 812, 441)
        ui.panel(rect)
        illustration = pygame.Rect(684, 166, 314, 386) if self._is_dreamcore else pygame.Rect(696, 155, 333, 409)
        if self._is_dreamcore:
            # Luminous porcelain character art frame on right of P5 modal
            art_card = pygame.Surface(illustration.size, pygame.SRCALPHA)
            pygame.draw.rect(art_card, (253, 238, 245, 224), art_card.get_rect(), border_radius=12)
            if level is not None:
                _, portrait, large = self._original_level_art(level)
                if large is not None:
                    lw, lh = large.get_size()
                    fit = 420 / max(1, max(lw, lh))
                    la_s = pygame.transform.smoothscale(large, (max(10, round(lw * fit)), max(10, round(lh * fit))))
                    la_s.set_alpha(96)
                    art_card.blit(la_s, la_s.get_rect(center=(illustration.width // 2 + 12, illustration.height // 2 - 12)))
                if portrait is not None:
                    pw, ph = portrait.get_size()
                    crop_h = max(10, round(ph * 0.78))
                    sub = portrait.subsurface(pygame.Rect(0, 0, pw, crop_h)).copy()
                    target_h = illustration.height - 16
                    tw = max(10, round(pw * target_h / crop_h))
                    sm = pygame.transform.smoothscale(sub, (tw, target_h))
                    art_card.blit(sm, sm.get_rect(midbottom=(illustration.width // 2, illustration.height)))
            else:
                lotus = self.event_ui._lotus_frame(24, 92)
                art_card.blit(lotus, lotus.get_rect(center=(illustration.width // 2, illustration.height // 2)))
            pygame.draw.rect(art_card, (214, 156, 184, 215), art_card.get_rect(), width=2, border_radius=12)
            self.screen.blit(art_card, illustration)
        elif self.event_ui:
            self._show_character_scene(level, illustration)
            self.event_ui.wash_image("mist_cloud", pygame.Rect(246, 478, 394, 86), 54,
                                     align="bottomleft")
        else:
            self._image("match", illustration)
            ui.tint(illustration, "background", 120 if level else 28)
            if level is not None:
                self._boss(level, illustration.inflate(-24, -21))
            ui.corner(illustration, 18)
        ui.text(caption, (269, 193), 20, tone, role="display" if self._is_dreamcore else "body")
        if self.event_ui and hasattr(self.event_ui, "chromatic_text"):
            self.event_ui.chromatic_text(title, (265, 229), 56, role="event_title",
                                         bold=True, max_width=410)
        else:
            ui.text(title, (265, 229), 56, role="event_title" if self.event_ui else "display",
                    bold=not self.event_ui, max_width=410)
        if self._is_dreamcore:
            self.event_ui.divider((270, 314), (661, 314))
        else:
            ui.rule((270, 314), (661, 314), tone)
        if dialogue:
            ui.wrap(dialogue, (270, 337), 390, 20, color="text" if self._is_dreamcore else "muted", max_lines=4)
        ui.text(hint, (270, 521), 18, "muted" if self._is_dreamcore else ("text" if self.event_ui else "muted"), max_width=410)
        if not self.event_ui:
            self._motif(pygame.Rect(269, 558, 395, 10))

    def draw_level_clear_overlay(self, level, all_clear=False):
        name = LEVEL_NAMES.get(level, ("岁家", ""))[0]
        self._result("全部通关" if all_clear else "关卡通关", f"炎国岁家 / {name}",
                     "" if all_clear else BOSS_WIN_LINES.get(level, ""),
                     "空格或点击 · 重新开始" if all_clear else "空格 · 进入下一关", level)

    def draw_game_over_overlay(self, winner, current_level=LevelType.LEVEL_1_CHONGYUE):
        if self.debug_mode:
            title = "调试胜利" if winner == BLACK_PLAYER else "调试失败"
            name = self.ui.theme.characters.get(current_level, {}).get("name",
                   LEVEL_NAMES.get(current_level, ("测试关", ""))[0])
            self._result(title, f"Debug / {name}", "", "空格或点击 · 重试")
            return
        if self.mode in {"pvp", "net"}:
            title = {BLACK_PLAYER: "黑方胜出", WHITE_PLAYER: "白方胜出"}.get(winner, "对局结束")
            self._result(title, "对局结算", "", "空格或点击 · 再开一局")
        else:
            self._result("挑战未过", LEVEL_NAMES.get(current_level, ("岁家", ""))[0],
                         BOSS_LOSE_LINES.get(current_level, ""), "空格或点击 · 重试", current_level, "danger")

    def draw_environment_announcement(self, text, color, duration=None):
        ui = self.ui
        rect = pygame.Rect(384, 58, 536, 62) if self._is_dreamcore else pygame.Rect(135, 75, 501, 61)
        if self.event_ui:
            if hasattr(self.event_ui, "announcement_plate"):
                self.event_ui.announcement_plate(rect)
            else:
                pygame.draw.rect(self.screen, ui.c("panel"), rect)
                self.event_ui.image("tip_background", rect)
        else:
            ui.panel(rect)
        if self._is_dreamcore:
            self.event_ui._blit_text(self.screen, text, (rect.centerx, rect.centery - 1), 24,
                                     (56, 24, 42), role="event_title", shadow_rgb=(255, 248, 251), max_width=450)
        else:
            ui.diamond((157, rect.centery), 5, "danger")
            ui.text(text, rect.center, 24, anchor="center", max_width=435)

    def draw_pause_menu(self, music_volume, effects_volume):
        ui = self.ui
        ui.tint(self.screen.get_rect(), "background", 183)
        self._pause_panel(music_volume, effects_volume)

    def _pause_panel(self, music_volume, effects_volume):
        ui = self.ui
        ui.panel(pygame.Rect(375, 109, 530, 502))
        if self.event_ui and hasattr(self.event_ui, "chromatic_text"):
            t_rect = self.event_ui.chromatic_text("暂  停" if self._is_dreamcore else "暂停",
                                                  (411, 142), 37, role="event_title", bold=True, offset=1)
            if self._is_dreamcore:
                self.event_ui.modal_seal((t_rect.right + 18, t_rect.centery), "园")
        else:
            ui.text("暂停", (411, 142), 37, role="event_title" if self.event_ui else "display",
                    bold=not self.event_ui)
        if self._is_dreamcore:
            self.event_ui.divider((411, 202), (869, 202))
        else:
            ui.rule((411, 202), (869, 202))
        self.pause_menu_rects.clear()

        def action(key, label, rect, primary=False):
            if self.event_ui and rect.width > 86:
                rect = self.event_ui.action_bounds(rect)
            ui.button(rect, label, primary=primary)
            self.pause_menu_rects[key] = rect

        action("resume", "继续游戏", pygame.Rect(411, 226, 458, 43), True)
        for key, name, value, y in (
            ("music", "背景音乐", music_volume, 292),
            ("effects", "音效与语音", effects_volume, 351),
            ("skin", "皮肤", ui.theme.name, 410),
        ):
            ui.text(name, (413, y + 18), 21, role="display" if self._is_dreamcore else "body", anchor="midleft")
            left = "skin_previous" if key == "skin" else f"{key}_down"
            right = "skin_next" if key == "skin" else f"{key}_up"
            action(left, "<" if key == "skin" else "-" if self.event_ui else "−", pygame.Rect(610, y, 38, 36))
            action(right, ">" if key == "skin" else "+", pygame.Rect(831, y, 38, 36))
            ui.text(value if key == "skin" else f"{value:.0%}", (739, y + 18), 20,
                    anchor="center", role="display" if (key == "skin" and self._is_dreamcore) else ("body" if key == "skin" else "number"),
                    max_width=169)
        if self._is_dreamcore:
            self.event_ui.divider((411, 477), (869, 477))
        else:
            ui.rule((411, 477), (869, 477))
        action("main_menu", "回到主菜单", pygame.Rect(411, 507, 222, 45))
        action("exit", "退出游戏", pygame.Rect(647, 507, 222, 45))
