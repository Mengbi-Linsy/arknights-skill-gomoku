"""Pygame 资源管理、绘制与界面交互命中测试。"""

import pygame
from branding import GAME_TITLE

from constants import *


class GameRenderer:
    BOSS_VOICE_KEYS = frozenset({
        "win_chongyue", "lose_chongyue", "win_nian", "lose_nian",
        "win_dusk", "lose_dusk", "win_shu", "lose_shu",
        "win_wang", "lose_wang",
    })

    """
    负责所有 pygame 绘制逻辑：
    - 绘制棋盘网格与星位
    - 绘制黑白棋子
    - 绘制冰冻标记
    - 绘制侧边信息面板（当前回合提示等）
    - 坐标转换（鼠标像素 ↔ 棋盘行列）
    - 图片/音频资源加载与管理
    """

    def __init__(self, screen: pygame.Surface):
        """
        初始化渲染器。

        参数:
            screen: pygame 主窗口 Surface 对象
        """
        self.screen = screen
        self.pointer = pygame.mouse.get_pos
        self.font = pygame.font.SysFont(UI_FONT_FAMILY, UI_FONT_SIZE_BODY)
        self.small_font = pygame.font.SysFont(UI_FONT_FAMILY, UI_FONT_SIZE_SMALL)
        self.big_font = pygame.font.SysFont(UI_FONT_FAMILY, UI_FONT_SIZE_DISPLAY)
        self.title_font = pygame.font.SysFont(UI_FONT_FAMILY, UI_FONT_SIZE_TITLE)

        # 图片资源字典
        self.images: dict[str, pygame.Surface] = {}
        # 音效资源字典
        self.sounds: dict[str, pygame.mixer.Sound] = {}
        # 技能按钮矩形字典：{SkillType: pygame.Rect}，每次 draw_sidebar 时刷新
        self.button_rects: dict[SkillType, pygame.Rect] = {}
        self.board_skin_index = 0
        self.pause_menu_rects: dict[str, pygame.Rect] = {}
        # 加载所有资源
        self._load_assets()

    # ----------------------------------------------------------
    # 资源加载
    # ----------------------------------------------------------

    def _load_assets(self):
        """加载所有图片和音效资源。使用 try...except 防崩，失败时生成占位纯色方块/静默跳过。"""
        self._load_images()
        self._load_sounds()

    def _load_images(self):
        """加载背景图和 Boss 立绘，失败则生成纯色占位图。"""
        # PvP 背景图（不缩放，仅保存原始尺寸供后续使用）
        self._safe_load_image("bg_fight", IMAGE_PATHS.get("bg_fight", ""),
                              (WIDTH, HEIGHT), (30, 30, 40))

        # 背景图加载（缩放到窗口尺寸）
        bg_keys = {
            LevelType.LEVEL_1_CHONGYUE: "bg_level1",
            LevelType.LEVEL_2_NIAN: "bg_level2",
            LevelType.LEVEL_3_DUSK: "bg_level3",
            LevelType.LEVEL_4_SHU: "bg_level4",
            LevelType.LEVEL_5_WANG: "bg_level5",
        }
        for level, key in bg_keys.items():
            self._safe_load_image(key, IMAGE_PATHS[key],
                                  (WIDTH, HEIGHT),
                                  PLACEHOLDER_BG_COLORS[level])

        # Boss 立绘加载（放大到接近窗口高度，作为巨型半透明背景层）
        boss_keys = {
            LevelType.LEVEL_1_CHONGYUE: "boss_chongyue",
            LevelType.LEVEL_2_NIAN: "boss_nian",
            LevelType.LEVEL_3_DUSK: "boss_dusk",
            LevelType.LEVEL_4_SHU: "boss_shu",
            LevelType.LEVEL_5_WANG: "boss_wang",
        }
        # 立绘高度与窗口等高，宽度按比例缩放到约 600
        boss_size = (600, HEIGHT)
        for level, key in boss_keys.items():
            self._safe_load_image(key, IMAGE_PATHS[key],
                                  boss_size,
                                  PLACEHOLDER_BOSS_COLORS[level])
            # 设置半透明：alpha=110，使立绘成为半透明背景层
            if key in self.images:
                self.images[key].set_alpha(110)

    def _safe_load_image(self, key: str, path: str, size: tuple, fallback_color: tuple):
        """
        安全加载单张图片。成功则缩放并存入 self.images，失败则生成纯色占位图。

        参数:
            key: 图片在字典中的键名
            path: 图片文件路径
            size: (宽, 高) 目标尺寸
            fallback_color: 加载失败时使用的纯色 (R, G, B)
        """
        try:
            image = pygame.image.load(path).convert_alpha()
            image = pygame.transform.smoothscale(image, size)
            self.images[key] = image
        except (pygame.error, FileNotFoundError):
            # 加载失败：生成纯色占位 Surface
            placeholder = pygame.Surface(size, pygame.SRCALPHA)
            placeholder.fill(fallback_color)
            self.images[key] = placeholder

    def _load_sounds(self):
        """按统一默认增益加载音效；缺失资源时静默跳过。"""
        for key, path in SOUND_PATHS.items():
            if key == "bgm":
                continue  # BGM 走 music 模块，不在此加载
            try:
                sound = pygame.mixer.Sound(path)
                if key in self.BOSS_VOICE_KEYS:
                    sound.set_volume(BOSS_VOICE_VOLUME)
                else:
                    sound.set_volume(SOUND_EFFECT_VOLUME)
                self.sounds[key] = sound
            except (pygame.error, FileNotFoundError):
                pass  # 找不到音效文件就静默跳过

    def set_effect_volume(self, volume: float) -> None:
        """Set the live effects level while preserving the quieter voice mix."""
        effect_volume = max(0.0, min(1.0, volume))
        voice_ratio = BOSS_VOICE_VOLUME / SOUND_EFFECT_VOLUME if SOUND_EFFECT_VOLUME else 0.0
        for name, sound in self.sounds.items():
            sound.set_volume(effect_volume * voice_ratio if name in self.BOSS_VOICE_KEYS else effect_volume)

    def cycle_board_skin(self, direction: int = 1) -> None:
        self.board_skin_index = (self.board_skin_index + direction) % len(BOARD_SKINS)

    def get_board_skin_name(self) -> str:
        return BOARD_SKINS[self.board_skin_index]

    def play_sound(self, name: str):
        """
        安全播放音效。找不到音效文件则静默跳过。

        参数:
            name: 音效名（对应 SOUND_PATHS 的键，如 "place", "bomb" 等）
        """
        if name in self.sounds:
            try:
                self.sounds[name].play()
            except pygame.error:
                pass

    def get_bg_image(self, level: LevelType) -> pygame.Surface | None:
        """根据关卡获取背景图。"""
        bg_map = {
            LevelType.LEVEL_1_CHONGYUE: "bg_level1",
            LevelType.LEVEL_2_NIAN: "bg_level2",
            LevelType.LEVEL_3_DUSK: "bg_level3",
            LevelType.LEVEL_4_SHU: "bg_level4",
            LevelType.LEVEL_5_WANG: "bg_level5",
        }
        return self.images.get(bg_map.get(level, ""))

    def get_boss_image(self, level: LevelType) -> pygame.Surface | None:
        """根据关卡获取 Boss 立绘。"""
        boss_map = {
            LevelType.LEVEL_1_CHONGYUE: "boss_chongyue",
            LevelType.LEVEL_2_NIAN: "boss_nian",
            LevelType.LEVEL_3_DUSK: "boss_dusk",
            LevelType.LEVEL_4_SHU: "boss_shu",
            LevelType.LEVEL_5_WANG: "boss_wang",
        }
        return self.images.get(boss_map.get(level, ""))

    # ----------------------------------------------------------
    # 坐标转换
    # ----------------------------------------------------------

    def get_cell_from_pos(self, mouse_x: int, mouse_y: int) -> tuple | None:
        """
        将鼠标像素坐标转换为棋盘的行列坐标。

        参数:
            mouse_x: 鼠标 x 像素坐标
            mouse_y: 鼠标 y 像素坐标

        返回:
            (row, col) 元组，如果鼠标不在棋盘区域内则返回 None
        """
        # 判断鼠标是否在棋盘区域内部
        if (MARGIN - CELL_SIZE // 2 <= mouse_x <= MARGIN + BOARD_PX + CELL_SIZE // 2 and
                MARGIN - CELL_SIZE // 2 <= mouse_y <= MARGIN + BOARD_PX + CELL_SIZE // 2):
            # 计算最近的行列
            col = round((mouse_x - MARGIN) / CELL_SIZE)
            row = round((mouse_y - MARGIN) / CELL_SIZE)
            # 确保行列在有效范围内
            if 0 <= row < BOARD_SIZE and 0 <= col < BOARD_SIZE:
                return (row, col)
        return None

    def get_pixel_from_cell(self, row: int, col: int) -> tuple:
        """
        将棋盘行列坐标转换为像素坐标（棋子中心点）。

        参数:
            row: 棋盘行号
            col: 棋盘列号

        返回:
            (x, y) 像素坐标元组
        """
        x = MARGIN + col * CELL_SIZE
        y = MARGIN + row * CELL_SIZE
        return (x, y)

    # ----------------------------------------------------------
    # 棋盘绘制
    # ----------------------------------------------------------

    def draw_board(self, level: LevelType = LevelType.LEVEL_1_CHONGYUE, pvp_mode: bool = False):
        """
        绘制 15×15 五子棋棋盘。
        渲染层级（Z-Index 由低到高）：
        1. 全屏背景图（根据关卡或 PvP 模式）
        2. 巨型半透明 Boss 立绘（居中偏右，垫在棋盘和侧边栏底下）
        3. 棋盘黑色网格线 + 星位
        4. 右侧玻璃态半透明遮罩（侧边栏底色）

        参数:
            level: 当前关卡，用于选择背景图
            pvp_mode: 是否为双人对战模式（使用专用背景，不显示Boss立绘）
        """
        # ---- 第1层：全屏背景图或所选棋盘配色 ----
        if self.board_skin_index == 1:
            self.screen.fill(BG_COLOR)
        elif self.board_skin_index == 2:
            self.screen.fill((113, 124, 111))
        elif pvp_mode:
            background_image = self.images.get("bg_fight")
            if background_image is not None:
                background_image = pygame.transform.scale(background_image, (WIDTH, HEIGHT))
                self.screen.blit(background_image, (0, 0))
            else:
                self.screen.fill((20, 20, 30))
        else:
            background_image = self.get_bg_image(level)
            if background_image is not None:
                self.screen.blit(background_image, (0, 0))
            else:
                self.screen.fill(BG_COLOR)

        # ---- 第2层：巨型半透明 Boss 立绘（居中偏右） ----
        if self.board_skin_index == 0 and not pvp_mode:
            boss_image = self.get_boss_image(level)
            if boss_image is not None:
                # 立绘居中偏右：让立绘跨越棋盘右侧和侧边栏区域
                boss_x = (WIDTH - boss_image.get_width()) // 2 + 40  # 偏右偏移
                boss_y = (HEIGHT - boss_image.get_height()) // 2
                self.screen.blit(boss_image, (boss_x, boss_y))

        # ---- 第3层：棋盘网格线 ----
        if self.board_skin_index == 1:
            grid_color = (77, 55, 37)
        elif self.board_skin_index == 2:
            grid_color = (43, 51, 45)
        else:
            grid_color = LINE_COLOR
        for i in range(BOARD_SIZE):
            # 横线：从第 i 行的左边画到右边
            start_x = MARGIN
            start_y = MARGIN + i * CELL_SIZE
            end_x = MARGIN + (BOARD_SIZE - 1) * CELL_SIZE
            end_y = start_y
            pygame.draw.line(self.screen, grid_color, (start_x, start_y), (end_x, end_y), 1)

            # 竖线：从第 i 列的顶部画到底部
            start_x = MARGIN + i * CELL_SIZE
            start_y = MARGIN
            end_x = start_x
            end_y = MARGIN + (BOARD_SIZE - 1) * CELL_SIZE
            pygame.draw.line(self.screen, grid_color, (start_x, start_y), (end_x, end_y), 1)

        # 星位标记（天元 + 四个角星）
        star_positions = [
            (3, 3), (3, 7), (3, 11),
            (7, 3), (7, 7), (7, 11),
            (11, 3), (11, 7), (11, 11)
        ]
        star_radius = 4
        for row, col in star_positions:
            x, y = self.get_pixel_from_cell(row, col)
            pygame.draw.circle(self.screen, grid_color, (x, y), star_radius)

        # ---- 第4层：右侧玻璃态半透明遮罩 ----
        panel_x = MARGIN * 2 + BOARD_PX
        glass_panel = pygame.Surface((PANEL_WIDTH, HEIGHT), pygame.SRCALPHA)
        glass_panel.fill(GLASS_ALPHA)
        self.screen.blit(glass_panel, (panel_x, 0))

    def draw_piece(self, row: int, col: int, player: int):
        """
        在指定位置绘制一个棋子。

        参数:
            row: 棋盘行号
            col: 棋盘列号
            player: 棋子类型（BLACK_PLAYER=1 黑子, WHITE_PLAYER=2 白子）
        """
        x, y = self.get_pixel_from_cell(row, col)

        if player == BLACK_PLAYER:
            # 黑子：先画黑色填充圆，再画边框让棋子更立体
            pygame.draw.circle(self.screen, BLACK_STONE, (x, y), PIECE_RADIUS)
            pygame.draw.circle(self.screen, STONE_BORDER, (x, y), PIECE_RADIUS, 1)
        elif player == WHITE_PLAYER:
            # 白子：白色填充 + 灰色边框（边框让白子在浅色背景上可见）
            pygame.draw.circle(self.screen, WHITE_STONE, (x, y), PIECE_RADIUS)
            pygame.draw.circle(self.screen, STONE_BORDER, (x, y), PIECE_RADIUS, 1)

    def draw_all_pieces(self, board_grid: list):
        """
        遍历棋盘数据，绘制所有棋子和种子。

        参数:
            board_grid: 15×15 的二维列表，board[row][col] 存储棋子/种子类型
        """
        for row in range(BOARD_SIZE):
            for col in range(BOARD_SIZE):
                piece = board_grid[row][col]
                if piece == SEED:
                    self.draw_seed(row, col)
                elif piece != EMPTY:
                    self.draw_piece(row, col, piece)

    def draw_seed(self, row: int, col: int):
        """
        在指定位置绘制一颗种子（绿色方块，带藤蔓纹理感）。

        参数:
            row, col: 棋盘坐标
        """
        x, y = self.get_pixel_from_cell(row, col)
        half = CELL_SIZE // 2 - 2
        # 深绿色方块底色
        seed_rect = pygame.Rect(x - half, y - half, half * 2, half * 2)
        pygame.draw.rect(self.screen, (60, 140, 50), seed_rect, border_radius=4)
        # 亮绿色描边
        pygame.draw.rect(self.screen, (120, 210, 80), seed_rect, 2, border_radius=4)
        # 内部十字纹理（模拟藤蔓/嫩芽）
        cx, cy = x, y
        inner = 5
        pygame.draw.line(self.screen, (160, 240, 120), (cx - inner, cy), (cx + inner, cy), 2)
        pygame.draw.line(self.screen, (160, 240, 120), (cx, cy - inner), (cx, cy + inner), 2)

    def draw_frozen(self, frozen_grid: list):
        """
        绘制冰冻标记：在冰冻格子上覆盖半透明蓝色方块。

        参数:
            frozen_grid: 15×15 的二维列表，frozen[row][col] 为 True 表示冰冻
        """
        for row in range(BOARD_SIZE):
            for col in range(BOARD_SIZE):
                if frozen_grid[row][col]:
                    x, y = self.get_pixel_from_cell(row, col)
                    half = CELL_SIZE // 2
                    # 创建一个半透明的蓝色方块 Surface
                    overlay = pygame.Surface((CELL_SIZE, CELL_SIZE), pygame.SRCALPHA)
                    overlay.fill(FROZEN_COLOR)  # 使用带 alpha 通道的颜色
                    self.screen.blit(overlay, (x - half, y - half))

    def draw_skill_target_preview(self, active_skill: SkillType, board_grid: list) -> None:
        """Highlight the cell or area currently targeted by a selected skill."""
        mouse_x, mouse_y = self.pointer()
        target_cell = self.get_cell_from_pos(mouse_x, mouse_y)
        if target_cell is None:
            return

        target_row, target_col = target_cell
        if active_skill == SkillType.BOMB:
            overlay = pygame.Surface((CELL_SIZE * 3, CELL_SIZE * 3), pygame.SRCALPHA)
            overlay.fill((255, 50, 50, 100))
            left = MARGIN + (target_col - 1) * CELL_SIZE
            top = MARGIN + (target_row - 1) * CELL_SIZE
            self.screen.blit(overlay, (left, top))
            pygame.draw.rect(
                self.screen, (255, 80, 80),
                pygame.Rect(left, top, CELL_SIZE * 3, CELL_SIZE * 3), 2,
            )
        elif active_skill == SkillType.FREEZE:
            self._draw_skill_cell_preview(target_row, target_col, (100, 180, 255, 120), (120, 200, 255))
        elif active_skill == SkillType.PUNCH:
            column_rect = pygame.Rect(
                MARGIN + target_col * CELL_SIZE - CELL_SIZE // 2,
                MARGIN - CELL_SIZE // 2,
                CELL_SIZE,
                BOARD_PX + CELL_SIZE,
            )
            overlay = pygame.Surface(column_rect.size, pygame.SRCALPHA)
            overlay.fill((255, 80, 50, 120))
            self.screen.blit(overlay, column_rect)
            pygame.draw.rect(self.screen, (255, 120, 60), column_rect, 2)
        elif active_skill == SkillType.PLANT:
            fill_color = (80, 220, 80, 120) if board_grid[target_row][target_col] == EMPTY else (255, 50, 50, 120)
            self._draw_skill_cell_preview(target_row, target_col, fill_color, (120, 240, 80))

    def _draw_skill_cell_preview(self, row: int, col: int, fill_color: tuple,
                                 border_color: tuple) -> None:
        center_x, center_y = self.get_pixel_from_cell(row, col)
        cell_rect = pygame.Rect(
            center_x - CELL_SIZE // 2,
            center_y - CELL_SIZE // 2,
            CELL_SIZE,
            CELL_SIZE,
        )
        overlay = pygame.Surface((CELL_SIZE, CELL_SIZE), pygame.SRCALPHA)
        overlay.fill(fill_color)
        self.screen.blit(overlay, cell_rect)
        pygame.draw.rect(self.screen, border_color, cell_rect, 2)

    def draw_sidebar(self, game_state, current_player: int,
                     bomb_count: int, freeze_count: int, undo_count: int,
                     active_skill, current_level: LevelType = LevelType.LEVEL_1_CHONGYUE,
                     game_over: bool = False, winner: int = EMPTY,
                     shift_count: int = 0, punch_count: int = 0,
                     plant_count: int = 0):
        """
        绘制右侧信息面板：关卡名、回合提示、技能按钮及剩余次数、操作说明。
        注：Boss立绘已移至 draw_board 作为半透明背景层，此处不再绘制。

        参数:
            game_state: GameState 枚举，当前游戏状态
            current_player: 当前轮到谁（BLACK_PLAYER 或 WHITE_PLAYER）
            bomb_count: 炸弹剩余次数
            freeze_count: 冰冻剩余次数
            undo_count: 悔棋剩余次数
            active_skill: 当前选中的技能（SkillType 或 None）
            current_level: 当前关卡
            game_over: 游戏是否结束
            winner: 获胜方
            shift_count: 移位剩余次数（仅第一关重岳）
            punch_count: 破阵剩余次数（第二关起解锁）
            plant_count: 播种剩余次数（第五关起解锁）
        """
        panel_x = MARGIN * 2 + BOARD_PX
        self.button_rects.clear()
        level_names = {
            LevelType.LEVEL_1_CHONGYUE: "第一关 · 重岳",
            LevelType.LEVEL_2_NIAN: "第二关 · 年",
            LevelType.LEVEL_3_DUSK: "第三关 · 夕",
            LevelType.LEVEL_4_SHU: "第四关 · 黍",
            LevelType.LEVEL_5_WANG: "第五关 · 望",
        }
        level_text = level_names.get(current_level, "")
        level_surface = self.title_font.render(level_text, True, WIN_BG)
        level_surface.set_alpha(240)
        level_rect = level_surface.get_rect(midleft=(panel_x + 15, 34))
        self.screen.blit(level_surface, level_rect)

        sep1_y = 62
        pygame.draw.line(self.screen, (150, 150, 160),
                         (panel_x + 10, sep1_y), (panel_x + PANEL_WIDTH - 10, sep1_y), 1)
        turn_y = sep1_y + 12
        turn_text, turn_color = self._get_turn_status(
            game_state, current_player, active_skill, game_over, winner
        )
        turn_surface = self.font.render(turn_text, True, turn_color)
        self.screen.blit(turn_surface, (panel_x + 15, turn_y))

        skill_tip = SKILL_TIPS.get(current_level, "")
        tip_y = turn_y + self.font.get_linesize() + 5
        if skill_tip:
            tip_height = self._draw_wrapped_text(
                skill_tip, self.small_font, (224, 204, 145),
                panel_x + 15, tip_y, PANEL_WIDTH - 30,
                self.small_font.get_linesize() + UI_TEXT_LINE_GAP,
                max_lines=2,
            )
            sep2_y = tip_y + tip_height + 8
        else:
            sep2_y = turn_y + self.font.get_linesize() + 12
        pygame.draw.line(self.screen, (150, 150, 160),
                         (panel_x + 10, sep2_y), (panel_x + PANEL_WIDTH - 10, sep2_y), 1)
        skill_label = self.font.render("— 技能 —", True, TEXT_COLOR)
        self.screen.blit(skill_label, (panel_x + 15, sep2_y + 10))
        buttons_bottom = self._draw_skill_buttons(
            panel_x, sep2_y + 48, current_level, active_skill,
            shift_count, punch_count, bomb_count, freeze_count,
            plant_count, undo_count,
        )

        sep_line_y = buttons_bottom + 5
        pygame.draw.line(self.screen, (150, 150, 160),
                         (panel_x + 10, sep_line_y),
                         (panel_x + PANEL_WIDTH - 10, sep_line_y), 1)
        self._draw_sidebar_footer(panel_x, sep_line_y, current_level)

    def _get_turn_status(self, game_state, current_player, active_skill,
                         game_over, winner) -> tuple[str, tuple]:
        if game_state == GameState.ALL_CLEAR:
            return "全部通关！", WIN_BG
        if game_state == GameState.LEVEL_CLEAR:
            return "关卡通关！", WIN_BG
        if game_over:
            winner_text = {
                BLACK_PLAYER: "黑方获胜！",
                WHITE_PLAYER: "白方获胜！",
            }.get(winner, "游戏结束")
            return winner_text, WIN_BG
        if game_state == GameState.SKILL_SELECT:
            skill_names = {
                SkillType.BOMB: "炸弹",
                SkillType.FREEZE: "冰冻",
                SkillType.PUNCH: "破阵",
                SkillType.PLANT: "耕耘",
            }
            return f"请选择{skill_names.get(active_skill, '')}目标", HIGHLIGHT_COLOR
        if game_state == GameState.AI_TURN:
            return "AI 思考中...", TEXT_COLOR
        if current_player == BLACK_PLAYER:
            return "当前：黑方回合", TEXT_COLOR
        return "当前：白方回合", TEXT_COLOR

    def _draw_skill_buttons(self, panel_x: int, start_y: int,
                            current_level: LevelType, active_skill,
                            shift_count: int, punch_count: int,
                            bomb_count: int, freeze_count: int,
                            plant_count: int, undo_count: int) -> int:
        button_width = PANEL_WIDTH - 30
        button_height = 38
        button_gap = 10
        mouse_x, mouse_y = self.pointer()
        skill_order = [
            (SkillType.SHIFT, shift_count, f"移位 ({shift_count})",
             current_level == LevelType.LEVEL_1_CHONGYUE and shift_count > 0),
            (SkillType.PUNCH, punch_count, f"破阵 ({punch_count})", punch_count > 0),
            (SkillType.BOMB, bomb_count, f"炸弹 ({bomb_count})", bomb_count > 0),
            (SkillType.FREEZE, freeze_count, f"冰冻 ({freeze_count})", freeze_count > 0),
            (SkillType.PLANT, plant_count, f"耕耘 ({plant_count})", plant_count > 0),
            (SkillType.UNDO, undo_count, f"悔棋 ({undo_count})", undo_count > 0),
        ]
        button_y = start_y
        for skill_type, count, label, is_visible in skill_order:
            if not is_visible:
                continue
            button_rect = pygame.Rect(panel_x + 15, button_y, button_width, button_height)
            self._draw_skill_button(
                button_rect, label, count > 0, active_skill == skill_type,
                mouse_x, mouse_y,
            )
            self.button_rects[skill_type] = button_rect
            button_y += button_height + button_gap
        return button_y - button_gap

    def _draw_sidebar_footer(self, panel_x: int, divider_y: int,
                             current_level: LevelType) -> None:
        hint_lines = [
            "操作说明：",
            "  点击棋盘落子",
            "  点击技能按钮使用",
            "  ESC 退出游戏",
        ]
        hint_y = divider_y + 14
        hint_line_height = self.small_font.get_linesize() + 2
        for index, line in enumerate(hint_lines):
            hint_color = (220, 220, 225) if index else (255, 255, 255)
            hint_surface = self.small_font.render(line, True, hint_color)
            self.screen.blit(hint_surface, (panel_x + 10, hint_y))
            hint_y += hint_line_height

        poem_lines = BOSS_POEMS.get(current_level, [])
        if not poem_lines:
            return
        poem_start_y = HEIGHT - 68
        poem_line_height = self.small_font.get_linesize() + 5
        pygame.draw.line(self.screen, (145, 145, 155),
                         (panel_x + 10, poem_start_y - 8),
                         (panel_x + PANEL_WIDTH - 10, poem_start_y - 8), 1)
        for index, line in enumerate(poem_lines):
            poem_surface = self.small_font.render(line, True, (224, 204, 145))
            poem_rect = poem_surface.get_rect(
                centerx=panel_x + PANEL_WIDTH // 2,
                y=poem_start_y + index * poem_line_height,
            )
            self.screen.blit(poem_surface, poem_rect)

    def _draw_skill_button(self, rect: pygame.Rect, text: str, enabled: bool,
                           active: bool, mouse_x: int, mouse_y: int):
        """
        绘制一个技能按钮（明日方舟风格：圆角矩形 + 暗金/亮蓝选中配色）。

        参数:
            rect: 按钮矩形区域
            text: 按钮文字
            enabled: 是否可用（有剩余次数）
            active: 是否为当前选中状态
            mouse_x, mouse_y: 鼠标坐标（用于悬停高亮）
        """
        # 选择按钮配色
        if not enabled:
            fill_color = BTN_DISABLED
            border_color = BTN_BORDER
            text_color = (140, 140, 140)
        elif active:
            fill_color = BTN_ACTIVE       # 暗金色底色
            border_color = BTN_BORDER_ACTIVE  # 金色描边
            text_color = TEXT_COLOR
        elif rect.collidepoint(mouse_x, mouse_y):
            fill_color = BTN_HOVER        # 悬停浅灰
            border_color = (160, 160, 170)
            text_color = TEXT_COLOR
        else:
            fill_color = BTN_COLOR        # 深灰底色
            border_color = BTN_BORDER     # 浅灰描边
            text_color = TEXT_COLOR

        # 圆角矩形按钮（border_radius=8）
        pygame.draw.rect(self.screen, fill_color, rect, border_radius=8)
        pygame.draw.rect(self.screen, border_color, rect, 2, border_radius=8)

        # 绘制按钮文字（居中，抗锯齿）
        text_surface = self.small_font.render(text, True, text_color)
        text_rect = text_surface.get_rect(center=rect.center)
        self.screen.blit(text_surface, text_rect)

    def get_skill_from_pos(self, mouse_x: int, mouse_y: int) -> SkillType | None:
        """
        根据鼠标坐标判断点击了哪个技能按钮。
        仅遍历 self.button_rects（由 draw_sidebar 实时维护），
        使用 rect.collidepoint 做精确碰撞检测，彻底消除硬编码坐标带来的判定偏移。

        参数:
            mouse_x, mouse_y: 鼠标坐标

        返回:
            对应的 SkillType，如果没点到任何按钮则返回 None
        """
        for skill, rect in self.button_rects.items():
            if rect.collidepoint(mouse_x, mouse_y):
                return skill
        return None

    def draw_last_move_highlight(self, row: int, col: int):
        """
        在最后一手棋子上绘制红色高亮标记，帮助玩家看清 AI 的落子。

        参数:
            row, col: 最后一手棋子的坐标
        """
        if row is None or col is None:
            return
        x, y = self.get_pixel_from_cell(row, col)
        # 画一个红色小圆点作为标记
        dot_radius = 5
        pygame.draw.circle(self.screen, HIGHLIGHT_COLOR, (x, y), dot_radius)

    def draw_win_highlight(self, win_cells: list):
        """
        用醒目的红色粗线段将获胜的 5 颗棋子依次连接起来，
        并在每颗获胜棋子上绘制金色光晕，让玩家一眼看出连珠位置。

        参数:
            win_cells: 获胜坐标列表 [(r1, c1), (r2, c2), ...]
        """
        if not win_cells or len(win_cells) < 2:
            return

        # 按行列排序，确保线段绘制顺序正确（沿方向线绘制）
        # 由于 win_cells 来自单方向扫描，顺序是连续的，直接使用即可

        # 先绘制金色光晕（在棋子周围画稍大的半透明圆）
        for row, col in win_cells:
            x, y = self.get_pixel_from_cell(row, col)
            # 金色光晕
            pygame.draw.circle(self.screen, WIN_HIGHLIGHT_COLOR, (x, y), PIECE_RADIUS + 3, 3)

        # 绘制红色粗线段连接所有获胜棋子
        points = [self.get_pixel_from_cell(r, c) for r, c in win_cells]
        if len(points) >= 2:
            pygame.draw.lines(self.screen, WIN_LINE_COLOR, False, points, WIN_LINE_WIDTH)

    def draw_level_clear_overlay(self, level: LevelType, all_clear: bool = False):
        """
        绘制关卡通关弹窗（含 Boss 台词）。

        参数:
            level: 通关的关卡
            all_clear: 是否为全部通关
        """
        # 1. 半透明黑色遮罩
        overlay = pygame.Surface((WIDTH, HEIGHT), pygame.SRCALPHA)
        overlay.fill(OVERLAY_COLOR)
        self.screen.blit(overlay, (0, 0))

        # 获取 Boss 台词（非全通时）
        boss_line = BOSS_WIN_LINES.get(level, "") if not all_clear else ""

        # 弹窗高度根据是否有台词动态调整
        if boss_line:
            popup_w, popup_h = 500, 310
        elif all_clear:
            popup_w, popup_h = 420, 240
        else:
            popup_w, popup_h = 420, 220

        popup_x = (WIDTH - popup_w) // 2
        popup_y = (HEIGHT - popup_h) // 2
        popup_rect = pygame.Rect(popup_x, popup_y, popup_w, popup_h)

        popup_bg = pygame.Surface((popup_w, popup_h), pygame.SRCALPHA)
        popup_bg.fill((255, 255, 255, 245))
        self.screen.blit(popup_bg, (popup_x, popup_y))
        pygame.draw.rect(self.screen, WIN_BG, popup_rect, 3, border_radius=8)

        # 3. 通关文字
        if all_clear:
            clear_text = "通关！岁影平息"
            clear_color = (180, 30, 30)  # 深红色
            sub_text = "恭喜击败所有岁相碎片"
        else:
            boss_names = {
                LevelType.LEVEL_1_CHONGYUE: "重岳",
                LevelType.LEVEL_2_NIAN: "年",
                LevelType.LEVEL_3_DUSK: "夕",
                LevelType.LEVEL_4_SHU: "黍",
                LevelType.LEVEL_5_WANG: "望",
            }
            reward_names = {
                LevelType.LEVEL_1_CHONGYUE: "武艺(破阵)",
                LevelType.LEVEL_2_NIAN: "熔铸(炸弹)",
                LevelType.LEVEL_3_DUSK: "画影(冰冻)",
                LevelType.LEVEL_4_SHU: "耕耘",
                LevelType.LEVEL_5_WANG: "（权能待解锁）",
            }
            boss_name = boss_names.get(level, "???")
            reward_name = reward_names.get(level, "")
            clear_text = f"击败【{boss_name}】！"
            clear_color = (0, 0, 0)
            sub_text = f"获得权能：{reward_name}"

        clear_surface = self.big_font.render(clear_text, True, clear_color)
        clear_rect = clear_surface.get_rect(center=(WIDTH // 2, popup_y + 45))
        self.screen.blit(clear_surface, clear_rect)

        sub_surface = self.font.render(sub_text, True, (60, 60, 60))
        sub_rect = sub_surface.get_rect(center=(WIDTH // 2, popup_y + 85))
        self.screen.blit(sub_surface, sub_rect)

        # ---- Boss 台词（玩家获胜，在通关文字下方） ----
        current_y_offset = popup_y + 115
        if boss_line:
            # 台词区域背景（淡色）
            line_bg_rect = pygame.Rect(popup_x + 20, current_y_offset - 4, popup_w - 40, 66)
            line_bg = pygame.Surface((line_bg_rect.width, line_bg_rect.height), pygame.SRCALPHA)
            line_bg.fill((255, 240, 200, 180))  # 淡金色半透明底
            self.screen.blit(line_bg, (line_bg_rect.x, line_bg_rect.y))

            # Boss 名字标签
            boss_tag = boss_names.get(level, "")
            tag_text = f"【{boss_tag}】"
            tag_surface = self.small_font.render(tag_text, True, (160, 100, 30))
            tag_rect = tag_surface.get_rect(x=popup_x + 30, y=current_y_offset + 2)
            self.screen.blit(tag_surface, tag_rect)

            # 台词正文（自动换行）
            self._draw_wrapped_text(boss_line, self.small_font, (80, 60, 40),
                                    popup_x + 30, current_y_offset + 22,
                                    popup_w - 60, self.small_font.get_linesize() + 2,
                                    max_lines=2)
            current_y_offset += 68

        # 4. 操作提示
        if all_clear:
            hint_text = "按 空格键 或 点击屏幕 重新开始"
        else:
            next_level_names = {
                LevelType.LEVEL_1_CHONGYUE: "第二关 · 年",
                LevelType.LEVEL_2_NIAN: "第三关 · 夕",
                LevelType.LEVEL_3_DUSK: "第四关 · 黍",
                LevelType.LEVEL_4_SHU: "第五关 · 望",
            }
            next_name = next_level_names.get(level, "")
            if next_name:
                hint_text = f"按 空格键 进入{next_name}"
            else:
                hint_text = "恭喜通关全部关卡！"
        hint_surface = self.small_font.render(hint_text, True, (100, 100, 100))
        hint_rect = hint_surface.get_rect(center=(WIDTH // 2, current_y_offset + 15))
        self.screen.blit(hint_surface, hint_rect)

        quit_text = "按 ESC 退出游戏"
        quit_surface = self.small_font.render(quit_text, True, (130, 130, 130))
        quit_rect = quit_surface.get_rect(center=(WIDTH // 2, current_y_offset + 38))
        self.screen.blit(quit_surface, quit_rect)

    def _draw_wrapped_text(self, text: str, font: pygame.font.Font, color: tuple,
                           x: int, y: int, max_width: int, line_height: int,
                           max_lines: int | None = None) -> int:
        """
        在限定宽度内换行并裁剪到可用行数，返回实际占用高度。
        """
        line_height = max(line_height, font.get_linesize())
        wrapped_lines = []
        current_line = ""
        closing_punctuation = "，。！？；：、）》】”’」』〕〉）》）"
        for char in text:
            if char == "\n":
                wrapped_lines.append(current_line)
                current_line = ""
                continue
            test_line = current_line + char
            if font.size(test_line)[0] <= max_width:
                current_line = test_line
            else:
                if (char in closing_punctuation and len(current_line) > 1
                        and font.size(current_line[-1] + char)[0] <= max_width):
                    wrapped_lines.append(current_line[:-1])
                    current_line = current_line[-1] + char
                else:
                    if current_line:
                        wrapped_lines.append(current_line)
                    current_line = char
        if current_line:
            wrapped_lines.append(current_line)

        if max_lines is not None and len(wrapped_lines) > max_lines:
            wrapped_lines = wrapped_lines[:max_lines]
            final_line = wrapped_lines[-1]
            while final_line and font.size(final_line + "…")[0] > max_width:
                final_line = final_line[:-1]
            wrapped_lines[-1] = final_line + "…"

        previous_clip = self.screen.get_clip()
        text_area = pygame.Rect(x, y, max_width, line_height * len(wrapped_lines))
        self.screen.set_clip(previous_clip.clip(text_area))
        for line_index, line in enumerate(wrapped_lines):
            line_surface = font.render(line, True, color)
            self.screen.blit(line_surface, (x, y + line_index * line_height))
        self.screen.set_clip(previous_clip)
        return line_height * len(wrapped_lines)

    def draw_environment_announcement(self, text: str, color: tuple,
                                      center_y: int = 36) -> None:
        """Draw an outlined center banner for boss environment effects."""
        text_surface = self.big_font.render(text, True, color)
        text_rect = text_surface.get_rect(center=(WIDTH // 2, center_y))
        shadow_surface = self.big_font.render(text, True, (0, 0, 0))
        for offset_x, offset_y in ((-1, -1), (-1, 1), (1, -1), (1, 1)):
            self.screen.blit(shadow_surface, (text_rect.x + offset_x, text_rect.y + offset_y))
        self.screen.blit(text_surface, text_rect)

    def draw_game_over_overlay(self, winner: int, current_level: LevelType = LevelType.LEVEL_1_CHONGYUE):
        """
        绘制游戏结束弹窗：半透明黑色遮罩 + 居中弹窗 + 胜利信息 + Boss 台词。

        参数:
            winner: 获胜方（BLACK_PLAYER 或 WHITE_PLAYER）
            current_level: 当前关卡（用于显示 Boss 台词）
        """
        # 1. 半透明黑色遮罩覆盖整个窗口
        overlay = pygame.Surface((WIDTH, HEIGHT), pygame.SRCALPHA)
        overlay.fill(OVERLAY_COLOR)
        self.screen.blit(overlay, (0, 0))

        # 获取 Boss 台词（玩家输给 AI 时）
        boss_line = ""
        boss_name = ""
        if winner == WHITE_PLAYER:
            boss_line = BOSS_LOSE_LINES.get(current_level, "")
            boss_names = {
                LevelType.LEVEL_1_CHONGYUE: "重岳",
                LevelType.LEVEL_2_NIAN: "年",
                LevelType.LEVEL_3_DUSK: "夕",
                LevelType.LEVEL_4_SHU: "黍",
                LevelType.LEVEL_5_WANG: "望",
            }
            boss_name = boss_names.get(current_level, "")

        # 弹窗高度根据是否有台词动态调整
        if boss_line:
            popup_w, popup_h = 500, 310
        else:
            popup_w, popup_h = 400, 200

        popup_x = (WIDTH - popup_w) // 2
        popup_y = (HEIGHT - popup_h) // 2
        popup_rect = pygame.Rect(popup_x, popup_y, popup_w, popup_h)

        # 弹窗底色（白色半透明）
        popup_bg = pygame.Surface((popup_w, popup_h), pygame.SRCALPHA)
        popup_bg.fill((255, 255, 255, 245))
        self.screen.blit(popup_bg, (popup_x, popup_y))

        # 弹窗边框（红色调表示失败）
        lose_border_color = (200, 50, 50) if winner == WHITE_PLAYER else WIN_BG
        pygame.draw.rect(self.screen, lose_border_color, popup_rect, 3, border_radius=8)

        # 3. 胜利/失败文字
        if winner == BLACK_PLAYER:
            win_text = "黑方胜利！"
            win_color = (0, 0, 0)
        elif winner == WHITE_PLAYER:
            win_text = "白方胜利！"
            win_color = (180, 30, 30)  # 红色突出失败
        else:
            win_text = "游戏结束"
            win_color = (100, 100, 100)

        win_surface = self.big_font.render(win_text, True, win_color)
        win_rect = win_surface.get_rect(center=(WIDTH // 2, popup_y + 45))
        self.screen.blit(win_surface, win_rect)

        # 副标题
        if winner == WHITE_PLAYER:
            sub_text = "你被击败了..."
            sub_color = (140, 40, 40)
        else:
            sub_text = ""
            sub_color = (60, 60, 60)

        current_y_offset = popup_y + 80
        if sub_text:
            sub_surface = self.font.render(sub_text, True, sub_color)
            sub_rect = sub_surface.get_rect(center=(WIDTH // 2, current_y_offset))
            self.screen.blit(sub_surface, sub_rect)
            current_y_offset += 30

        # ---- Boss 台词（玩家输） ----
        if boss_line:
            # 台词区域背景
            line_bg_rect = pygame.Rect(popup_x + 20, current_y_offset, popup_w - 40, 66)
            line_bg = pygame.Surface((line_bg_rect.width, line_bg_rect.height), pygame.SRCALPHA)
            line_bg.fill((240, 225, 225, 180))  # 淡红半透明底
            self.screen.blit(line_bg, (line_bg_rect.x, line_bg_rect.y))

            # Boss 名字标签
            tag_text = f"【{boss_name}】"
            tag_surface = self.small_font.render(tag_text, True, (180, 40, 40))
            tag_rect = tag_surface.get_rect(x=popup_x + 30, y=current_y_offset + 4)
            self.screen.blit(tag_surface, tag_rect)

            # 台词正文
            self._draw_wrapped_text(boss_line, self.small_font, (100, 40, 40),
                                    popup_x + 30, current_y_offset + 24,
                                    popup_w - 60, self.small_font.get_linesize() + 2,
                                    max_lines=2)
            current_y_offset += 68

        # 4. 重新开始提示
        restart_text = "点击屏幕 或 按空格键 重新开始"
        restart_surface = self.small_font.render(restart_text, True, (100, 100, 100))
        restart_rect = restart_surface.get_rect(center=(WIDTH // 2, current_y_offset + 10))
        self.screen.blit(restart_surface, restart_rect)

        # 5. 退出提示
        quit_text = "按 ESC 退出游戏"
        quit_surface = self.small_font.render(quit_text, True, (130, 130, 130))
        quit_rect = quit_surface.get_rect(center=(WIDTH // 2, current_y_offset + 32))
        self.screen.blit(quit_surface, quit_rect)

    def draw_pause_menu(self, music_volume: float, sound_effect_volume: float) -> None:
        overlay = pygame.Surface((WIDTH, HEIGHT), pygame.SRCALPHA)
        overlay.fill(OVERLAY_COLOR)
        self.screen.blit(overlay, (0, 0))

        panel_rect = pygame.Rect((WIDTH - 520) // 2, 90, 520, 480)
        panel_surface = pygame.Surface(panel_rect.size, pygame.SRCALPHA)
        panel_surface.fill((30, 34, 38, 248))
        self.screen.blit(panel_surface, panel_rect)
        pygame.draw.rect(self.screen, BTN_BORDER, panel_rect, 2, border_radius=8)

        title_surface = self.title_font.render("暂停菜单", True, WIN_BG)
        self.screen.blit(title_surface, title_surface.get_rect(center=(WIDTH // 2, 132)))

        mouse_x, mouse_y = self.pointer()
        self.pause_menu_rects.clear()
        self._draw_pause_menu_button(
            "resume", "继续游戏", pygame.Rect((WIDTH - 220) // 2, 160, 220, 42),
            mouse_x, mouse_y,
        )
        self._draw_pause_volume_row("music", "背景音乐", music_volume, 224, mouse_x, mouse_y)
        self._draw_pause_volume_row("effects", "音效与语音", sound_effect_volume, 282, mouse_x, mouse_y)

        self._draw_pause_menu_button(
            "skin_previous", "<", pygame.Rect(325, 338, 42, 38), mouse_x, mouse_y,
        )
        skin_text = self.small_font.render(
            f"皮肤：{self.get_board_skin_name()}", True, TEXT_COLOR
        )
        self.screen.blit(skin_text, skin_text.get_rect(center=(WIDTH // 2, 357)))
        self._draw_pause_menu_button(
            "skin_next", ">", pygame.Rect(493, 338, 42, 38), mouse_x, mouse_y,
        )

        self._draw_pause_menu_button(
            "main_menu", "回到主菜单", pygame.Rect((WIDTH - 220) // 2, 402, 220, 40),
            mouse_x, mouse_y,
        )
        self._draw_pause_menu_button(
            "exit", "退出游戏", pygame.Rect((WIDTH - 220) // 2, 452, 220, 40),
            mouse_x, mouse_y,
        )

    def _draw_pause_volume_row(self, setting: str, label: str, volume: float,
                               row_y: int, mouse_x: int, mouse_y: int) -> None:
        label_surface = self.font.render(label, True, TEXT_COLOR)
        self.screen.blit(label_surface, (220, row_y + 4))
        self._draw_pause_menu_button(
            f"{setting}_down", "-", pygame.Rect(425, row_y, 40, 36), mouse_x, mouse_y,
        )
        value_surface = self.font.render(f"{round(volume * 100)}%", True, TEXT_COLOR)
        self.screen.blit(value_surface, value_surface.get_rect(center=(510, row_y + 18)))
        self._draw_pause_menu_button(
            f"{setting}_up", "+", pygame.Rect(555, row_y, 40, 36), mouse_x, mouse_y,
        )

    def _draw_pause_menu_button(self, action: str, label: str, rect: pygame.Rect,
                                mouse_x: int, mouse_y: int) -> None:
        hovered = rect.collidepoint(mouse_x, mouse_y)
        fill_color = BTN_HOVER if hovered else BTN_COLOR
        border_color = (170, 180, 190) if hovered else BTN_BORDER
        pygame.draw.rect(self.screen, fill_color, rect, border_radius=6)
        pygame.draw.rect(self.screen, border_color, rect, 1, border_radius=6)
        label_surface = self.small_font.render(label, True, TEXT_COLOR)
        self.screen.blit(label_surface, label_surface.get_rect(center=rect.center))
        self.pause_menu_rects[action] = rect

    def get_pause_menu_action(self, mouse_x: int, mouse_y: int) -> str | None:
        for action, rect in self.pause_menu_rects.items():
            if rect.collidepoint(mouse_x, mouse_y):
                return action
        return None

    # ----------------------------------------------------------
    # 主菜单绘制
    # ----------------------------------------------------------

    def draw_main_menu(self):
        """
        绘制主菜单界面：
        - 背景图（或纯色底）
        - 游戏标题（大字）
        - 四个模式按钮：【普通模式】【快棋模式】【本地双人对战】【网络双人对战】
        """
        # 尝试加载背景，失败则用深色底
        bg = self.images.get("bg_fight")
        if bg is not None:
            scaled = pygame.transform.scale(bg, (WIDTH, HEIGHT))
            self.screen.blit(scaled, (0, 0))
        else:
            self.screen.fill((20, 20, 30))

        # 半透明遮罩
        overlay = pygame.Surface((WIDTH, HEIGHT), pygame.SRCALPHA)
        overlay.fill((0, 0, 0, 140))
        self.screen.blit(overlay, (0, 0))

        # 标题
        title_text = " ".join(GAME_TITLE)
        title_surface = self.big_font.render(title_text, True, WIN_BG)
        title_rect = title_surface.get_rect(center=(WIDTH // 2, 120))
        # 阴影
        for dx, dy in [(-2, -2), (-2, 2), (2, -2), (2, 2)]:
            shadow = self.big_font.render(title_text, True, (0, 0, 0))
            self.screen.blit(shadow, (title_rect.x + dx, title_rect.y + dy))
        self.screen.blit(title_surface, title_rect)

        # 副标题
        sub_text = "— 技能五子棋 —"
        sub_surface = self.font.render(sub_text, True, (180, 180, 180))
        sub_rect = sub_surface.get_rect(center=(WIDTH // 2, 170))
        self.screen.blit(sub_surface, sub_rect)

        # 三个模式按钮
        btn_w, btn_h = 280, 56
        btn_x = (WIDTH - btn_w) // 2
        start_y = 240
        gap = 24

        modes = [
            ("普通模式", "normal",    "经典关卡闯关，无时间限制"),
            ("快棋模式", "blitz",     "5秒落子时限，挑战极限"),
            ("本地双人对战", "pvp",  "纯净1v1，无技能无天灾"),
            ("网络双人对战", "net", "技能对弈")
        ]

        mouse_x, mouse_y = self.pointer()
        self._menu_button_rects = {}

        for i, (label, mode_key, desc) in enumerate(modes):
            y = start_y + i * (btn_h + gap)
            rect = pygame.Rect(btn_x, y, btn_w, btn_h)
            self._menu_button_rects[mode_key] = rect

            # 悬停效果
            hover = rect.collidepoint(mouse_x, mouse_y)
            if hover:
                bg_color = (60, 80, 120)
                border_color = (140, 180, 240)
            else:
                bg_color = (35, 40, 55)
                border_color = (80, 85, 100)

            # 按钮背景（圆角模拟：直接画矩形）
            pygame.draw.rect(self.screen, bg_color, rect, border_radius=8)
            pygame.draw.rect(self.screen, border_color, rect, 2, border_radius=8)

            # 按钮标签
            label_surface = self.font.render(label, True, TEXT_COLOR)
            label_rect = label_surface.get_rect(center=(btn_x + btn_w // 2, y + btn_h // 2 - 8))
            self.screen.blit(label_surface, label_rect)

            # 描述文字
            desc_surface = self.small_font.render(desc, True, (195, 195, 205))
            desc_rect = desc_surface.get_rect(center=(btn_x + btn_w // 2, y + btn_h // 2 + 16))
            self.screen.blit(desc_surface, desc_rect)

        # 底部版本信息
        ver_text = "v3.0优化 · 按下 ESC 退出"
        ver_surface = self.small_font.render(ver_text, True, (190, 190, 200))
        ver_rect = ver_surface.get_rect(center=(WIDTH // 2, HEIGHT - 30))
        self.screen.blit(ver_surface, ver_rect)

    def get_menu_click(self, mouse_x: int, mouse_y: int) -> str | None:
        """
        检测主菜单按钮点击。

        返回:
            被点击的模式键名 ('normal', 'blitz', 'pvp')，或 None
        """
        for key, rect in getattr(self, '_menu_button_rects', {}).items():
            if rect.collidepoint(mouse_x, mouse_y):
                return key
        return None

    # ----------------------------------------------------------
    # 倒计时绘制（快棋模式）
    # ----------------------------------------------------------

    def draw_timer(self, remaining_ms: int, limit_ms: int = BLITZ_TIME_LIMIT):
        """
        在侧边栏顶部绘制倒计时条和数字。

        参数:
            remaining_ms: 剩余毫秒数
            limit_ms: 总时限毫秒数
        """
        panel_x = MARGIN * 2 + BOARD_PX
        bar_x = panel_x + 10
        bar_y = 400
        bar_w = TIMER_BAR_WIDTH
        bar_h = TIMER_BAR_HEIGHT

        # 倒计时条背景
        pygame.draw.rect(self.screen, TIMER_BAR_BG,
                         (bar_x, bar_y, bar_w, bar_h), border_radius=4)

        # 填充比例
        ratio = max(0.0, min(1.0, remaining_ms / limit_ms))
        fill_w = int(bar_w * ratio)

        # 颜色：绿(>2s) → 黄(1~2s) → 红(<1s)
        if ratio > 0.4:
            fill_color = TIMER_BAR_FILL
        elif ratio > 0.2:
            fill_color = TIMER_BAR_WARN
        else:
            fill_color = TIMER_BAR_DANGER

        if fill_w > 0:
            pygame.draw.rect(self.screen, fill_color,
                             (bar_x, bar_y, fill_w, bar_h), border_radius=4)

        # 倒计时数字
        secs = remaining_ms / 1000.0
        timer_text = f"{secs:.1f}s"
        timer_color = TEXT_COLOR if ratio > 0.2 else TIMER_BAR_DANGER
        timer_surface = self.big_font.render(timer_text, True, timer_color)
        timer_rect = timer_surface.get_rect(
            center=(panel_x + PANEL_WIDTH // 2, bar_y + bar_h + 28))
        self.screen.blit(timer_surface, timer_rect)

