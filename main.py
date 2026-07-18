"""
技能五子棋 - 主程序模块
========================
包含 GameRenderer 渲染类、Board 棋盘逻辑类、AIPlayer AI类，
以及游戏主循环。
"""

#不知道为什么冰冻和种子棋子不是一个绘制逻辑，冰冻也不存在于棋盘的枚举状态里，怀疑是后加的功能导致ai忘记之前代码另起一段

import pygame
import sys
import os
import random

import constants
from constants import *
import socket
import threading
import queue
import json
from tkinter import Tk, simpledialog


# ============================================================
# 类1：Board —— 棋盘逻辑层
# ============================================================

class Board:
    """
    棋盘数据管理类，负责：
    - 存储 15×15 棋盘状态 (grid)
    - 存储冰冻标记 (frozen)
    - 落子、胜负判定、悔棋、炸弹/冰冻技能
    - 记录落子历史 (history)，用于悔棋
    - 种子系统：grid[r][c] == SEED(3) 表示该格为种子，不可落子
    """

    def __init__(self, size: int = BOARD_SIZE):
        """
        初始化棋盘。

        参数:
            size: 棋盘大小，默认 15
        """
        self.size = size
        # 棋盘数据：二维列表，grid[row][col] 取值 EMPTY/BLACK_PLAYER/WHITE_PLAYER
        self.grid = [[EMPTY for _ in range(size)] for _ in range(size)]
        # 冰冻标记：True 表示该位置不可落子
        self.frozen = [[False for _ in range(size)] for _ in range(size)]
        # 落子历史：每个元素为 (row, col, player)
        self.history = []
        # 种子生命周期字典：{(row, col): 剩余存活回合数}
        self.seed_timers: dict[tuple, int] = {}

    def reset(self):
        """
        重置棋盘：清空所有棋子、种子、冰冻标记、落子历史和种子生命周期。
        """
        self.grid = [[EMPTY for _ in range(self.size)] for _ in range(self.size)]
        self.frozen = [[False for _ in range(self.size)] for _ in range(self.size)]
        self.history = []
        self.seed_timers.clear()

    def is_empty(self, row: int, col: int) -> bool:
        """
        判断某个位置是否可以落子。

        条件：
        1. 坐标在棋盘范围内
        2. 该位置没有棋子（EMPTY）且不是种子（SEED）
        3. 该位置没有被冰冻

        返回:
            True 表示可以落子，False 表示不可落子
        """
        if not (0 <= row < self.size and 0 <= col < self.size):
            return False
        if self.grid[row][col] != EMPTY:
            return False
        if self.frozen[row][col]:
            return False
        return True

    def place(self, row: int, col: int, player: int) -> bool:
        """
        在指定位置落子。

        参数:
            row: 行号
            col: 列号
            player: 落子方（BLACK_PLAYER 或 WHITE_PLAYER）

        返回:
            True 表示落子成功，False 表示落子失败（位置不可用）
        """
        if not self.is_empty(row, col):
            return False
        self.grid[row][col] = player
        self.history.append((row, col, player))
        return True

    def undo(self) -> tuple | None:
        """
        撤销最后一步落子。

        返回:
            被撤销的 (row, col, player) 元组；如果无棋可悔则返回 None
        """
        if not self.history:
            return None
        row, col, player = self.history.pop()
        self.grid[row][col] = EMPTY
        return (row, col, player)

    def check_win(self, row: int, col: int, player: int) -> tuple[bool, list]:
        """
        检查在 (row, col) 落子后，player 是否形成五连珠。

        从落子位置向 8 个方向（4 条线）扫描，统计连续相同棋子的数量。

        参数:
            row: 最后落子的行号
            col: 最后落子的列号
            player: 落子方

        返回:
            (True, 获胜坐标列表) 如果形成五连珠获胜
            (False, []) 如果没有获胜
            获胜坐标列表包含连成五子（或以上）的所有坐标，例如 [(r1,c1), (r2,c2), ...]
        """
        # 4 个方向对：(水平, 垂直, 对角线\, 反对角线/)
        directions = [
            (0, 1),   # 水平：左右方向
            (1, 0),   # 垂直：上下方向
            (1, 1),   # 对角线 \：左上到右下
            (1, -1),  # 反对角线 /：右上到左下
        ]

        for dr, dc in directions:
            # 收集该方向线上的所有连续同色棋子坐标
            cells = [(row, col)]  # 包含落子位置本身

            # 向正方向延伸
            for step in range(1, 5):
                r = row + dr * step
                c = col + dc * step
                if 0 <= r < self.size and 0 <= c < self.size and self.grid[r][c] == player:
                    cells.append((r, c))
                else:
                    break

            # 向反方向延伸
            for step in range(1, 5):
                r = row - dr * step
                c = col - dc * step
                if 0 <= r < self.size and 0 <= c < self.size and self.grid[r][c] == player:
                    cells.append((r, c))
                else:
                    break

            # 任意方向连成 5 子即获胜
            if len(cells) >= 5:
                return (True, cells)

        return (False, [])

    def freeze_cell(self, row: int, col: int) -> bool:
        """
        冰冻指定格子，使其不可落子。

        参数:
            row: 行号
            col: 列号

        返回:
            True 冰冻成功，False 失败（已有棋子或已冰冻）
        """
        if not (0 <= row < self.size and 0 <= col < self.size):
            return False
        if self.grid[row][col] != EMPTY:
            return False
        if self.frozen[row][col]:
            return False
        self.frozen[row][col] = True
        return True

    def bomb(self, row: int, col: int) -> list:
        """
        炸弹技能：清除选中格及其周围 8 格（3×3 区域）内的所有棋子和种子。
        注意：只清除棋子和种子，不清除冰冻标记。
        炸弹使用后，历史记录中对应的棋子也会被清理。

        参数:
            row: 中心行号
            col: 中心列号

        返回:
            被清除的棋子/种子列表，每个元素为 (r, c, player/seed)
        """
        removed = []
        # 先收集被清除的棋子和种子
        for dr in (-1, 0, 1):
            for dc in (-1, 0, 1):
                r, c = row + dr, col + dc
                if 0 <= r < self.size and 0 <= c < self.size:
                    if self.grid[r][c] != EMPTY:
                        removed.append((r, c, self.grid[r][c]))
                        self.grid[r][c] = EMPTY
                        # 清除种子时同步清理生命周期
                        self.seed_timers.pop((r, c), None)

        # 从历史记录中移除被炸弹清除的棋子（种子不在history中，无需处理）
        if removed:
            removed_set = {(r, c) for r, c, _ in removed}
            self.history = [h for h in self.history if (h[0], h[1]) not in removed_set]

        return removed

    def get_valid_moves(self) -> list:
        """
        获取所有可落子的位置。

        返回:
            [(row, col), ...] 列表
        """
        moves = []
        for r in range(self.size):
            for c in range(self.size):
                if self.is_empty(r, c):
                    moves.append((r, c))
        return moves

    def plant_seed(self, row: int, col: int, lifespan: int = 4) -> bool:
        """
        在指定空地播下种子（SEED=3）。
        种子格不可落子，炸弹/破阵可清除。

        参数:
            row: 行号
            col: 列号
            lifespan: 初始生命周期（回合数），默认 4

        返回:
            True 播种成功，False 失败（非空地）
        """
        if not (0 <= row < self.size and 0 <= col < self.size):
            return False
        if self.grid[row][col] != EMPTY:
            return False
        self.grid[row][col] = SEED
        self.seed_timers[(row, col)] = lifespan
        return True

    def spread_seeds(self) -> list:
        """
        种子蔓延 + 枯萎衰老处理。

        步骤：
        a. 遍历现有种子(SEED)，每颗有 30% 概率向随机相邻空地蔓延一格。
           新蔓延的种子赋予独立初始寿命 4。
        b. 遍历所有种子，寿命 -1。
        c. 寿命 <= 0 的种子枯萎消失（grid 从 3 变 0，从 seed_timers 中移除）。

        返回:
            新蔓延的种子坐标列表 [(r, c), ...]
        """
        import random
        newly_spread = []
        # 先收集当前所有种子坐标
        seed_cells = []
        for r in range(self.size):
            for c in range(self.size):
                if self.grid[r][c] == SEED:
                    seed_cells.append((r, c))

        # 四方向偏移
        dirs = [(-1, 0), (1, 0), (0, -1), (0, 1)]

        # 蔓延生长
        for sr, sc in seed_cells:
            if random.random() < 0.35:
                random.shuffle(dirs)
                for dr, dc in dirs:
                    nr, nc = sr + dr, sc + dc
                    if 0 <= nr < self.size and 0 <= nc < self.size:
                        if self.grid[nr][nc] == EMPTY:
                            self.grid[nr][nc] = SEED
                            self.seed_timers[(nr, nc)] = 5  # 新蔓延种子独立寿命
                            newly_spread.append((nr, nc))
                            break  # 每个种子最多蔓延一格


        return newly_spread

#从spread_seeds函数中独立，从而实现种子蔓延由主机统一状态而枯萎状态各自更新
    def wither_seeds(self):
        withered = []
        for (sr, sc) in list(self.seed_timers.keys()):
            self.seed_timers[(sr, sc)] -= 1
            if self.seed_timers[(sr, sc)] <= 0:
                # 枯萎消失
                if self.grid[sr][sc] == SEED:
                    self.grid[sr][sc] = EMPTY
                del self.seed_timers[(sr, sc)]
                withered.append((sr, sc))

        if withered:
            print(f"🍂 种子枯萎！{len(withered)} 颗种子消失了：{withered}")

#⚠此函数完全未调用
    def get_all_seeds(self) -> list:
        """获取棋盘上所有种子坐标。返回 [(r, c), ...]"""
        seeds = []
        for r in range(self.size):
            for c in range(self.size):
                if self.grid[r][c] == SEED:
                    seeds.append((r, c))
        return seeds

    def get_empty_cells(self) -> list:
        """获取所有空地（值为EMPTY且未冰冻的格子）。返回 [(r, c), ...]"""
        empties = []
        for r in range(self.size):
            for c in range(self.size):
                if self.grid[r][c] == EMPTY and not self.frozen[r][c]:
                    empties.append((r, c))
        return empties


# ============================================================
# 类2：GameRenderer —— 游戏渲染器
# ============================================================

class GameRenderer:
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
        # 创建字体对象，用于在面板上显示文字（anti_alias=True 已在 render 调用时指定）
        # sysfont: 使用系统自带中文字体，"simsun" 是宋体
        self.font = pygame.font.SysFont("simsun", 20)
        self.small_font = pygame.font.SysFont("simsun", 14)
        self.big_font = pygame.font.SysFont("simsun", 32)
        self.title_font = pygame.font.SysFont("simsun", 26)

        # 图片资源字典
        self.images: dict[str, pygame.Surface] = {}
        # 音效资源字典
        self.sounds: dict[str, pygame.mixer.Sound] = {}
        # 技能按钮矩形字典：{SkillType: pygame.Rect}，每次 draw_sidebar 时刷新
        self.button_rects: dict[SkillType, pygame.Rect] = {}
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
            img = pygame.image.load(path).convert_alpha()
            img = pygame.transform.smoothscale(img, size)
            self.images[key] = img
        except (pygame.error, FileNotFoundError):
            # 加载失败：生成纯色占位 Surface
            placeholder = pygame.Surface(size, pygame.SRCALPHA)
            placeholder.fill(fallback_color)
            self.images[key] = placeholder

    def _load_sounds(self):
        """加载所有音效，设置音量：特效音 1.0，Boss台词语音 0.8，BGM 单独走 music 模块。失败则静默跳过。"""
        # Boss 台词语音键集合，用于特殊音量设置
        boss_voice_keys = {"win_chongyue", "lose_chongyue", "win_nian", "lose_nian", "win_dusk", "lose_dusk", "win_shu", "lose_shu", "win_wang", "lose_wang"}

        for key, path in SOUND_PATHS.items():
            if key == "bgm":
                continue  # BGM 走 music 模块，不在此加载
            try:
                snd = pygame.mixer.Sound(path)
                if key in boss_voice_keys:
                    snd.set_volume(0.8)  # Boss 台词音量略低，避免盖过其他音效
                else:
                    snd.set_volume(1.0)  # 特效音拉满
                self.sounds[key] = snd
            except (pygame.error, FileNotFoundError):
                pass  # 找不到音效文件就静默跳过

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
        # ---- 第1层：全屏背景图 ----
        if pvp_mode:
            bg_img = self.images.get("bg_fight")
            if bg_img is not None:
                bg_img = pygame.transform.scale(bg_img, (WIDTH, HEIGHT))
                self.screen.blit(bg_img, (0, 0))
            else:
                self.screen.fill((20, 20, 30))
        else:
            bg_img = self.get_bg_image(level)
            if bg_img is not None:
                self.screen.blit(bg_img, (0, 0))
            else:
                self.screen.fill(BG_COLOR)

        # ---- 第2层：巨型半透明 Boss 立绘（居中偏右） ----
        if not pvp_mode:
            boss_img = self.get_boss_image(level)
            if boss_img is not None:
                # 立绘居中偏右：让立绘跨越棋盘右侧和侧边栏区域
                boss_x = (WIDTH - boss_img.get_width()) // 2 + 40  # 偏右偏移
                boss_y = (HEIGHT - boss_img.get_height()) // 2
                self.screen.blit(boss_img, (boss_x, boss_y))

        # ---- 第3层：棋盘黑色网格线 ----
        for i in range(BOARD_SIZE):
            # 横线：从第 i 行的左边画到右边
            start_x = MARGIN
            start_y = MARGIN + i * CELL_SIZE
            end_x = MARGIN + (BOARD_SIZE - 1) * CELL_SIZE
            end_y = start_y
            pygame.draw.line(self.screen, LINE_COLOR, (start_x, start_y), (end_x, end_y), 1)

            # 竖线：从第 i 列的顶部画到底部
            start_x = MARGIN + i * CELL_SIZE
            start_y = MARGIN
            end_x = start_x
            end_y = MARGIN + (BOARD_SIZE - 1) * CELL_SIZE
            pygame.draw.line(self.screen, LINE_COLOR, (start_x, start_y), (end_x, end_y), 1)

        # 星位标记（天元 + 四个角星）
        star_positions = [
            (3, 3), (3, 7), (3, 11),
            (7, 3), (7, 7), (7, 11),
            (11, 3), (11, 7), (11, 11)
        ]
        star_radius = 4
        for row, col in star_positions:
            x, y = self.get_pixel_from_cell(row, col)
            pygame.draw.circle(self.screen, LINE_COLOR, (x, y), star_radius)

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

        # ★ 清除旧的按钮矩形记录，防止跨关卡/跨状态的坐标残留
        self.button_rects.clear()

        # ---- 关卡名（顶部，使用 title_font 更大更醒目） ----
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
        self.screen.blit(level_surface, (panel_x + 15, 20))

        # ---- 分隔线 ----
        sep1_y = 62
        pygame.draw.line(self.screen, (150, 150, 160),
                         (panel_x + 10, sep1_y), (panel_x + PANEL_WIDTH - 10, sep1_y), 1)

        # ---- 回合/状态提示 ----
        turn_y = sep1_y + 12
        if game_state == GameState.ALL_CLEAR:
            turn_text = "全部通关！"
            turn_color = WIN_BG
        elif game_state == GameState.LEVEL_CLEAR:
            turn_text = "关卡通关！"
            turn_color = WIN_BG
        elif game_over:
            if winner == BLACK_PLAYER:
                turn_text = "黑方获胜！"
            elif winner == WHITE_PLAYER:
                turn_text = "白方获胜！"
            else:
                turn_text = "游戏结束"
            turn_color = WIN_BG
        elif game_state == GameState.SKILL_SELECT:
            skill_name = ""
            if active_skill == SkillType.BOMB:
                skill_name = "炸弹"
            elif active_skill == SkillType.FREEZE:
                skill_name = "冰冻"
            elif active_skill == SkillType.PUNCH:
                skill_name = "破阵"
            elif active_skill == SkillType.PLANT:
                skill_name = "耕耘"
            turn_text = f"请选择{skill_name}目标"
            turn_color = HIGHLIGHT_COLOR
        elif game_state == GameState.AI_TURN:
            turn_text = "AI 思考中..."
            turn_color = TEXT_COLOR
        else:
            if current_player == BLACK_PLAYER:
                turn_text = "当前：黑方回合"
            else:
                turn_text = "当前：白方回合"
            turn_color = TEXT_COLOR

        turn_surface = self.font.render(turn_text, True, turn_color)
        self.screen.blit(turn_surface, (panel_x + 15, turn_y))

        # ---- Boss 技能提示（回合数下方） ----
        skill_tip = SKILL_TIPS.get(current_level, "")
        if skill_tip:
            tip_y = turn_y + 26
            tip_surface = self.small_font.render(skill_tip, True, (200, 180, 100))
            self.screen.blit(tip_surface, (panel_x + 15, tip_y))

        # ---- 分隔线 ----
        sep2_y = tip_y + 30 if skill_tip else turn_y + 32
        pygame.draw.line(self.screen, (150, 150, 160),
                         (panel_x + 10, sep2_y), (panel_x + PANEL_WIDTH - 10, sep2_y), 1)

        # ---- 技能按钮区域 ----
        skill_label = self.font.render("— 技能 —", True, TEXT_COLOR)
        self.screen.blit(skill_label, (panel_x + 15, sep2_y + 10))

        # 按钮尺寸与布局（统一 Y-offset 递增，消除硬编码链式依赖）
        btn_width = 170
        btn_height = 38
        btn_x = panel_x + 15
        btn_gap = 10
        # ★ 基础 Y 偏移，后续每个按钮依次向下排列
        y_offset = sep2_y + 48

        mouse_x, mouse_y = pygame.mouse.get_pos()

        # ★ 按顺序统一遍历：移位 → 破阵 → 炸弹 → 冰冻 → 耕耘 → 悔棋
        #    只要剩余次数 > 0 就画出来，y_offset 自动递增，彻底杜绝坐标错位
        skill_order = [
            (SkillType.SHIFT,    shift_count,  f"⇄ 移位 ({shift_count})",
             lambda: current_level == LevelType.LEVEL_1_CHONGYUE and shift_count > 0),
            (SkillType.PUNCH,    punch_count,  f"👊 破阵 ({punch_count})",
             lambda: punch_count > 0),
            (SkillType.BOMB,     bomb_count,   f"💣 炸弹 ({bomb_count})",
             lambda: bomb_count > 0),
            (SkillType.FREEZE,   freeze_count, f"❄ 冰冻 ({freeze_count})",
             lambda: freeze_count > 0),
            (SkillType.PLANT,    plant_count,  f"🌱 耕耘 ({plant_count})",
             lambda: plant_count > 0),
            (SkillType.UNDO,     undo_count,   f"↩ 悔棋 ({undo_count})",
             lambda: undo_count > 0),
        ]

        for skill_enum, count, label, visible_check in skill_order:
            if visible_check():
                btn_rect = pygame.Rect(btn_x, y_offset, btn_width, btn_height)
                self._draw_skill_button(btn_rect, label, count > 0,
                                        active_skill == skill_enum,
                                        mouse_x, mouse_y)
                self.button_rects[skill_enum] = btn_rect
                y_offset += btn_height + btn_gap

        # ---- 分隔线 ----
        sep_line_y = y_offset + 5
        pygame.draw.line(self.screen, (150, 150, 160),
                         (panel_x + 10, sep_line_y),
                         (panel_x + PANEL_WIDTH - 10, sep_line_y), 1)

        # ---- 操作说明 ----
        hint_lines = [
            "操作说明：",
            "  点击棋盘落子",
            "  点击技能按钮使用",
            "  ESC 退出游戏",
        ]
        y_offset = sep_line_y + 18
        for line in hint_lines:
            hint_surface = self.small_font.render(line, True, TEXT_COLOR)
            self.screen.blit(hint_surface, (panel_x + 10, y_offset))
            y_offset += 22

        # ---- Boss 诗号（侧边栏底部，四言两句一行，淡金色优雅字体） ----
        poem_lines = BOSS_POEMS.get(current_level, [])
        if poem_lines:
            # 诗号区域从面板底部向上预留约 90px
            poem_start_y = HEIGHT - 95
            poem_line_height = 28

            # 绘制诗号区域分隔线
            pygame.draw.line(self.screen, (120, 120, 140),
                             (panel_x + 10, poem_start_y - 6),
                             (panel_x + PANEL_WIDTH - 10, poem_start_y - 6), 1)

            poem_color = (210, 190, 120)  # 淡金色
            for idx, line in enumerate(poem_lines):
                line_y = poem_start_y + idx * poem_line_height
                # 使用小号字体渲染，每行一句
                poem_surface = self.small_font.render(line, True, poem_color)
                # 居中显示
                poem_rect = poem_surface.get_rect(centerx=panel_x + PANEL_WIDTH // 2, y=line_y)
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
        popup_bg.fill((255, 255, 255, 230))
        self.screen.blit(popup_bg, (popup_x, popup_y))
        pygame.draw.rect(self.screen, WIN_BG, popup_rect, 4, border_radius=12)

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
            line_bg_rect = pygame.Rect(popup_x + 20, current_y_offset - 4, popup_w - 40, 50)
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
                                    popup_w - 60, 18)
            current_y_offset += 58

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
                           x: int, y: int, max_width: int, line_height: int):
        """
        在指定区域绘制自动换行的文本。

        参数:
            text: 要绘制的文本
            font: 字体对象
            color: 文字颜色
            x, y: 起始绘制坐标
            max_width: 每行最大像素宽度
            line_height: 行高
        """
        # 按字符逐个测量宽度，超出则换行
        current_line = ""
        current_y = y
        for char in text:
            test_line = current_line + char
            if font.size(test_line)[0] <= max_width:
                current_line = test_line
            else:
                # 当前行已满，绘制并换行
                line_surface = font.render(current_line, True, color)
                self.screen.blit(line_surface, (x, current_y))
                current_y += line_height
                current_line = char
        # 绘制最后一行
        if current_line:
            line_surface = font.render(current_line, True, color)
            self.screen.blit(line_surface, (x, current_y))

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
        popup_bg.fill((255, 255, 255, 230))
        self.screen.blit(popup_bg, (popup_x, popup_y))

        # 弹窗边框（红色调表示失败）
        lose_border_color = (200, 50, 50) if winner == WHITE_PLAYER else WIN_BG
        pygame.draw.rect(self.screen, lose_border_color, popup_rect, 4, border_radius=12)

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
            line_bg_rect = pygame.Rect(popup_x + 20, current_y_offset, popup_w - 40, 50)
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
                                    popup_w - 60, 18)
            current_y_offset += 58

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
        title_text = "岁 影 对 局"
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
            ("⚔ 普通模式", "normal",    "经典关卡闯关，无时间限制"),
            ("⏱ 快棋模式", "blitz",     "5秒落子时限，挑战极限"),
            ("👥 本地双人对战", "pvp",  "纯净1v1，无技能无天灾"),
            ("👥 网络双人对战", "net", "技能对弈")
        ]

        mouse_x, mouse_y = pygame.mouse.get_pos()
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
            desc_surface = self.small_font.render(desc, True, (150, 150, 160))
            desc_rect = desc_surface.get_rect(center=(btn_x + btn_w // 2, y + btn_h // 2 + 16))
            self.screen.blit(desc_surface, desc_rect)

        # 底部版本信息
        ver_text = "v2.0 · 按下 ESC 退出"
        ver_surface = self.small_font.render(ver_text, True, (100, 100, 100))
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
# 类3：AIPlayer —— 白棋 AI 对手
# ============================================================

class AIPlayer:
    """
    白棋 AI，使用贪心打分算法选择最佳落子位置。
    不使用 Minimax，仅遍历所有空位，分别评估进攻和防守价值。

    核心思路：
    - 对每个空位，模拟 AI（白方）落子后的进攻得分
    - 对每个空位，模拟玩家（黑方）落子后的防守得分
    - 总分 = max(进攻分, 防守分 × 0.9)
    - 选择总分最高的空位落子
    """

    # 四个方向向量：水平、垂直、对角线\、反对角线/
    DIRECTIONS = [(0, 1), (1, 0), (1, 1), (1, -1)]

    def __init__(self, board: Board, player: int = WHITE_PLAYER):
        """
        初始化 AI。

        参数:
            board: Board 实例引用
            player: AI 控制的棋子颜色（默认白方）
        """
        self.board = board
        self.ai_player = player
        self.human_player = BLACK_PLAYER if player == WHITE_PLAYER else WHITE_PLAYER

    def get_best_move(self) -> tuple:
        """
        AI 对外接口：遍历所有空位，返回最佳落子坐标。

        返回:
            (row, col) 最佳落子位置
        """
        valid_moves = self.board.get_valid_moves()

        # 如果棋盘为空（AI 先手），下天元
        if len(valid_moves) == self.board.size * self.board.size:
            center = self.board.size // 2
            return (center, center)

        best_score = -1
        best_move = valid_moves[0]  # 保底选择

        for row, col in valid_moves:
            # 进攻分：AI 在此落子的收益
            attack_score = self._evaluate_position(row, col, self.ai_player)
            # 防守分：如果玩家在此落子会怎样（× 0.9 让进攻优先）
            defend_score = self._evaluate_position(row, col, self.human_player)

            # 总分取进攻和防守的最大值
            total_score = max(attack_score, int(defend_score * 0.9))

            if total_score > best_score:
                best_score = total_score
                best_move = (row, col)

        return best_move

    def _evaluate_position(self, row: int, col: int, player: int) -> int:
        """
        评估在 (row, col) 落子对 player 的价值。

        模拟在此落子，然后扫描四个方向，根据连子数和开放端打分。

        参数:
            row: 行号
            col: 列号
            player: 评估的玩家

        返回:
            该位置的分数
        """
        total_score = 0

        # 模拟落子
        self.board.grid[row][col] = player

        # 对四个方向分别评估
        for dr, dc in self.DIRECTIONS:
            total_score += self._evaluate_direction(row, col, dr, dc, player)

        # 恢复棋盘
        self.board.grid[row][col] = EMPTY

        return total_score

    def _evaluate_direction(self, row: int, col: int, dr: int, dc: int, player: int) -> int:
        """
        评估某条方向线上的连子情况。

        参数:
            row, col: 落子位置
            dr, dc: 方向向量
            player: 玩家

        返回:
            该方向上的得分
        """
        # 向正方向扫描
        pos_count = 0       # 连续同色子数
        pos_open = False    # 正方向末端是否开放（空位）

        for step in range(1, 5):
            r = row + dr * step
            c = col + dc * step
            if 0 <= r < self.board.size and 0 <= c < self.board.size:
                if self.board.grid[r][c] == player:
                    pos_count += 1
                elif self.board.grid[r][c] == EMPTY:
                    pos_open = True
                    break
                else:
                    # 遇到对方棋子，被封堵
                    break
            else:
                # 出界，被封堵
                break

        # 向反方向扫描
        neg_count = 0       # 反方向连续同色子数
        neg_open = False    # 反方向末端是否开放（空位）

        for step in range(1, 5):
            r = row - dr * step
            c = col - dc * step
            if 0 <= r < self.board.size and 0 <= c < self.board.size:
                if self.board.grid[r][c] == player:
                    neg_count += 1
                elif self.board.grid[r][c] == EMPTY:
                    neg_open = True
                    break
                else:
                    break
            else:
                break

        # 总连子数（包含落子位置本身）
        total_count = pos_count + neg_count + 1
        # 开放端数量：两端都开放 = 2，一端开放 = 1，都不开放 = 0
        open_ends = (1 if pos_open else 0) + (1 if neg_open else 0)

        return self._score_pattern(total_count, open_ends)

    def _score_pattern(self, count: int, open_ends: int) -> int:
        """
        根据连子数和开放端数量打分。

        连子越多、开放端越多，分数越高。

        参数:
            count: 连子数（包含落子本身）
            open_ends: 开放端数量（0/1/2）

        返回:
            分数
        """
        # 已经五连或以上，直接最高分
        if count >= 5:
            return 100000

        if count == 4:
            if open_ends == 2:
                return 100000   # 活四：必胜
            elif open_ends == 1:
                return 10000    # 死四：威胁很大
            else:
                return 0        # 完全封死的四连无意义

        if count == 3:
            if open_ends == 2:
                return 10000    # 活三：极大威胁
            elif open_ends == 1:
                return 1000     # 死三：有一定威胁
            else:
                return 0

        if count == 2:
            if open_ends == 2:
                return 500      # 活二
            elif open_ends == 1:
                return 100      # 死二
            else:
                return 0

        if count == 1:
            if open_ends == 2:
                return 50       # 活一
            elif open_ends == 1:
                return 10       # 死一
            else:
                return 0

        return 0

# ============================================================
# 类4：网络连接
# ============================================================
class TCPSocket:
    def __init__(self,ip="127.0.0.1", port=PORT):
        self.msg_queue = queue.Queue()
        self.running = True
        self._conn=None
        self.peer_ip=ip
        self.port=port
        self._recv_buf=""
        self.sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        self.sock.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
        if constants.IS_HOST:
            # 主机模式：后台运行_host_loop，不阻塞主线程
            threading.Thread(target=self._host_loop, daemon=True).start()
        else:
            # 客户端模式：后台运行_client_loop
            threading.Thread(target=self._client_loop, daemon=True).start()

    def _host_loop(self):
        """主机模式：监听+等待连接"""
        self.sock.bind(("0.0.0.0", PORT))
        self.sock.listen(1)
        print("主机已启动，等待客机连接...")
        while self.running:  # 外层循环：连接断开后回到监听
            try:
                self._conn, addr = self.sock.accept()
                print(f"客机已连接：{addr}")
                self._recv_loop()  # 本次连接断开后，循环继续等待
                print("连接断开，等待重新连接...")
            except Exception as e:
                print(f"监听异常：{e}")
                break
    def _client_loop(self):
        """客机模式：主动连接主机"""
        try:
            self.sock.connect((self.peer_ip, self.port))
            self._conn = self.sock
            print("连接主机成功")
            self._recv_loop()
        except Exception as e:
            print(f"连接失败：{e}")

    def _recv_loop(self):
        """通用接收循环：处理粘包，按行拆分消息"""
        while self.running:
            try:
                data = self._conn.recv(1024)
                if not data:
                    print("对方主动关闭了连接")
                    break
                # 追加到缓冲区，按换行符拆分完整消息
                self._recv_buf += data.decode("utf-8")
                while "\n" in self._recv_buf:
                    line, self._recv_buf = self._recv_buf.split("\n", 1)
                    if line.strip():
                        msg = json.loads(line)
                        self.msg_queue.put(msg)
            except Exception as e:
                print(f"接收异常，连接断开：{e}")  # 打印具体错误
                break
        print("连接已断开")

    def send(self, msg_dict):
        """主线程调用：发送字典消息，自动加换行分隔"""
        if not self._conn:
            return
        try:
            data = (json.dumps(msg_dict) + "\n").encode("utf-8")
            self._conn.sendall(data)
        except Exception as e:
            print(f"发送失败：{e}")

    def close(self):
        self.running = False
        if self._conn:
            self._conn.close()
        self.sock.close()

# ============================================================
# 游戏主循环
# ============================================================
from typing import Optional
def main():
    """
    游戏主入口：
    - 初始化 pygame 窗口
    - 创建 Board、GameRenderer、AIPlayer 实例
    - 状态机驱动主循环：玩家落子 → AI 响应 + 技能系统
    """
    # 1. 初始化 pygame
    pygame.init()

    # 1.5 初始化音频 mixer
    try:
        pygame.mixer.init()
    except pygame.error:
        print("[音频] mixer 初始化失败，将静默运行")

    # 2. 创建窗口
    screen = pygame.display.set_mode((WIDTH, HEIGHT))
    pygame.display.set_caption("岁影对局 - 技能五子棋")

    # 3. 创建棋盘、渲染器、AI 实例
    board = Board()
    renderer = GameRenderer(screen)
    ai = AIPlayer(board)

    # 3.5 播放 BGM（循环）- 使用 music 模块加载 mp3，音量 30%
    try:
        pygame.mixer.music.load(os.path.join(SOUND_DIR, "bgm.mp3"))
        pygame.mixer.music.set_volume(0.15)
        pygame.mixer.music.play(-1)
    except (pygame.error, FileNotFoundError):
        print("[音频] BGM 加载失败，将静默运行")

    # 4. 游戏状态变量
    game_state = GameState.MAIN_MENU     # 状态机（启动时显示主菜单）
    game_mode = None                      # 'normal', 'blitz', 'pvp'
    current_player = BLACK_PLAYER        # 黑方先行（玩家）
#不用GameState的GameOver而是创建一个独立的game_over，疑似冗余
    game_over = False
    winner = EMPTY
    current_level = LevelType.LEVEL_1_CHONGYUE  # 当前关卡（默认第一关重岳）
    net: Optional[TCPSocket]=None


    # 5. 技能系统变量 - 第一关重岳：3次悔棋，3次移位，0炸弹，0冰冻，0破阵，0播种
    bomb_count = 0
    freeze_count = 0
    undo_count = 3
    shift_count = 3       # 第一关重岳专属：移位次数
    punch_count = 0       # 破阵次数（第二关起解锁）
    plant_count = 0       # 播种次数（第五关起解锁）
    active_skill = None   # 当前选中的技能

    # 6. 最后一手棋坐标（用于高亮标记）
    last_move_row = None
    last_move_col = None

    # 7. 获胜棋子坐标列表（用于游戏结束时的连线高亮）
    win_cells = []

    # 8. 环境系统：总回合计数器
    total_turns = 0

    # 9. 音效防重复播放标志位（防止 while 循环截断重播）
    is_win_sound_played = False   # 过关胜利音效
    is_lose_sound_played = False  # 失败音效

    # 10. 快棋模式倒计时：记录玩家回合开始的 tick
    blitz_turn_start = 0
    blitz_remaining_ms = BLITZ_TIME_LIMIT

#为什么主函数要自己写初始化状态而不是用该函数直接初始化？
    def init_level(first_level: LevelType = LevelType.LEVEL_1_CHONGYUE):
        """初始化/重置关卡状态（非局部变量需要显式声明）"""
        nonlocal current_level, game_state, current_player, game_over, winner
        nonlocal bomb_count, freeze_count, undo_count, shift_count, punch_count, plant_count
        nonlocal active_skill, last_move_row, last_move_col, win_cells, total_turns
        nonlocal is_win_sound_played, is_lose_sound_played, blitz_turn_start, blitz_remaining_ms

        current_level = first_level
        board.reset()
        game_state = GameState.PLAYER_TURN
        current_player = BLACK_PLAYER
        game_over = False
        winner = EMPTY
        active_skill = None
        last_move_row = None
        last_move_col = None
        win_cells = []
        total_turns = 0
        is_win_sound_played = False
        is_lose_sound_played = False
        blitz_turn_start = pygame.time.get_ticks()
        blitz_remaining_ms = BLITZ_TIME_LIMIT

        if current_level == LevelType.LEVEL_1_CHONGYUE:
            bomb_count = 0; freeze_count = 0; undo_count = 3
            shift_count = 3; punch_count = 0; plant_count = 0
        elif current_level == LevelType.LEVEL_2_NIAN:
            bomb_count = 0; freeze_count = 0; undo_count = 3
            shift_count = 0; punch_count = 1; plant_count = 0
        elif current_level == LevelType.LEVEL_3_DUSK:
            bomb_count = 1; freeze_count = 0; undo_count = 3
            shift_count = 0; punch_count = 1; plant_count = 0
        elif current_level == LevelType.LEVEL_4_SHU:
            bomb_count = 1; freeze_count = 1; undo_count = 4
            shift_count = 0; punch_count = 1; plant_count = 0
        else:  # LEVEL_5_WANG
            bomb_count = 1; freeze_count = 1; undo_count = 4
            shift_count = 0; punch_count = 1; plant_count = 1

    def init_net():
        """初始化/重置网络状态（非局部变量需要显式声明）"""
        nonlocal  current_level,game_state, current_player, game_over, winner
        nonlocal bomb_count, freeze_count, undo_count, shift_count, punch_count, plant_count
        nonlocal active_skill, last_move_row, last_move_col, win_cells, total_turns
        nonlocal is_win_sound_played, is_lose_sound_played
        nonlocal net

        current_level = LevelType.LEVEL_1_CHONGYUE
        board.reset()
        game_state = GameState.PLAYER_TURN
        current_player = BLACK_PLAYER
        game_over = False
        winner = EMPTY
        active_skill = None
        last_move_row = None
        last_move_col = None
        win_cells = []
        total_turns = 0
        is_win_sound_played = False
        is_lose_sound_played = False
        bomb_count = 1
        freeze_count =1
        punch_count = 1
        plant_count = 1
        undo_count  = 0
        shift_count = 0
        import constants
        port=PORT
        peer_ip=system_pop_input()
        if peer_ip and peer_ip.strip():
            peer_ip = peer_ip.strip()
            if ":" in peer_ip:
                ip, port = peer_ip.split(":")
                peer_ip = ip
                port = int(port)
            else:
                ip=peer_ip
                port=PORT
            constants.IS_HOST=False
            constants.IS_BLACK=False
            constants.IS_MY_TURN=False
            print("作为客机")
            net=TCPSocket(ip,port)

        else:
            constants.IS_HOST=True
            constants.IS_BLACK=True
            constants.IS_MY_TURN=True
            print("作为主机")
            net=TCPSocket()


    def system_pop_input(title="输入", prompt="请输入对方IP") -> str | None:
        """
        :param screen: pygame的画布self.screen
        :param prompt: 弹窗提示文字
        :return: 输入的字符串；按ESC返回None
        """

        root = Tk()
        root.withdraw()  # 隐藏主窗口，只弹出输入框
        res = simpledialog.askstring(title, prompt)
        return res

    # 11. 主循环
    clock = pygame.time.Clock()
    running = True

    while running:
        # ================================================
        # 主菜单状态：直接渲染菜单，跳过事件/游戏逻辑
        # ================================================
        if game_state == GameState.MAIN_MENU:
            renderer.draw_main_menu()
            pygame.display.flip()
            clock.tick(60)

            for event in pygame.event.get():
                if event.type == pygame.QUIT:
                    running = False
                elif event.type == pygame.KEYDOWN:
                    if event.key == pygame.K_ESCAPE:
                        running = False
                elif event.type == pygame.MOUSEBUTTONDOWN:
                    mx, my = pygame.mouse.get_pos()
                    mode = renderer.get_menu_click(mx, my)
                    if mode is not None:
                        game_mode = mode
                        print(f"\n{'='*50}")
                        if mode == 'normal':
                            print("进入【普通模式】- 经典关卡闯关")
                            init_level()
                        elif mode == 'blitz':
                            print("进入【快棋模式】- 5秒落子时限")
                            init_level()
                        elif mode =='pvp':
                            print("进入【本地双人对战】- 纯净1v1")
                            init_level()
                        elif mode =='net':
                            print("进入【网络模式】-网络对战")
                            init_net()

                        print(f"{'='*50}")
            continue

        # ================================================
        # 快棋模式：实时计算倒计时
        # ================================================
        if game_mode == 'blitz' and game_state == GameState.PLAYER_TURN and not game_over:
            now = pygame.time.get_ticks()
            elapsed = now - blitz_turn_start
            blitz_remaining_ms = max(0, BLITZ_TIME_LIMIT - elapsed)
            if blitz_remaining_ms <= 0:
                # 超时判负
                print("⏰ 时间到！你超时了，AI 获胜！")
                game_over = True
                winner = WHITE_PLAYER
                game_state = GameState.GAME_OVER
                if not is_lose_sound_played:
                    renderer.play_sound("lose")
                    lose_sound_key = BOSS_LOSE_SOUNDS.get(current_level, "")
                    if lose_sound_key:
                        renderer.play_sound(lose_sound_key)
                    is_lose_sound_played = True
                continue

        # ================================================
        # 事件处理
        # ================================================
        for event in pygame.event.get():
            # 关闭窗口
            if event.type == pygame.QUIT:
                running = False

            # 键盘事件
            elif event.type == pygame.KEYDOWN:
                if event.key == pygame.K_ESCAPE:
                    if game_over or game_state in (GameState.LEVEL_CLEAR, GameState.ALL_CLEAR, GameState.GAME_OVER):
                        # 从游戏返回主菜单
                        game_state = GameState.MAIN_MENU
                        game_mode = None
                        continue
                    running = False
                elif event.key == pygame.K_SPACE and game_state == GameState.LEVEL_CLEAR and current_level :
                    # 关卡通关 → 进入下一关
                    is_win_sound_played = False  # 重置音效标志
                    is_lose_sound_played = False  # 重置失败音效标志
                    # 快棋模式：重置倒计时
                    if game_mode == 'blitz':
                        blitz_turn_start = pygame.time.get_ticks()
                        blitz_remaining_ms = BLITZ_TIME_LIMIT
                    if current_level == LevelType.LEVEL_1_CHONGYUE:
                        # 进入第二关：移位不继承，解锁破阵
                        current_level = LevelType.LEVEL_2_NIAN
                        board.reset()
                        bomb_count = 0          # 炸弹暂不解锁
                        freeze_count = 0        # 冰冻暂不解锁
                        shift_count = 0         # 移位清零（不继承）
                        punch_count = 1         # 解锁破阵
                        plant_count = 0         # 播种暂不解锁
                        undo_count = undo_count # 保留悔棋
                        game_state = GameState.PLAYER_TURN
                        current_player = BLACK_PLAYER
                        game_over = False
                        winner = EMPTY
                        active_skill = None
                        last_move_row = None
                        last_move_col = None
                        win_cells = []
                        total_turns = 0
                        print("\n" + "=" * 50)
                        print("进入第二关 · 年！获得权能：武艺(破阵×1)")
                        print(f"继承悔棋次数：{undo_count}")
                        print("=" * 50)
                    elif current_level == LevelType.LEVEL_2_NIAN:
                        # 进入第三关：解锁炸弹
                        current_level = LevelType.LEVEL_3_DUSK
                        board.reset()
                        bomb_count = 1          # 解锁炸弹
                        freeze_count = 0        # 冰冻保持为0
                        shift_count = 0         # 移位清零（不继承）
                        punch_count = max(punch_count, 1)  # 保留破阵（至少1次）
                        plant_count = 0         # 播种暂不解锁
                        undo_count = undo_count # 保留悔棋
                        game_state = GameState.PLAYER_TURN
                        current_player = BLACK_PLAYER
                        game_over = False
                        winner = EMPTY
                        active_skill = None
                        last_move_row = None
                        last_move_col = None
                        win_cells = []
                        total_turns = 0
                        print("\n" + "=" * 50)
                        print("进入第三关 · 夕！获得权能：熔铸(炸弹×1)")
                        print(f"继承悔棋次数：{undo_count}，破阵次数：{punch_count}")
                        print("=" * 50)
                    elif current_level == LevelType.LEVEL_3_DUSK:
                        # 进入第四关：解锁冰冻，悔棋+1
                        current_level = LevelType.LEVEL_4_SHU
                        board.reset()
                        bomb_count = 1          # 保留炸弹
                        freeze_count = 1        # 解锁冰冻
                        shift_count = 0         # 移位清零（不继承）
                        punch_count = max(punch_count, 1)  # 保留破阵（至少1次）
                        plant_count = 0         # 播种暂不解锁
                        undo_count += 1         # 奖励悔棋+1
                        game_state = GameState.PLAYER_TURN
                        current_player = BLACK_PLAYER
                        game_over = False
                        winner = EMPTY
                        active_skill = None
                        last_move_row = None
                        last_move_col = None
                        win_cells = []
                        total_turns = 0
                        print("\n" + "=" * 50)
                        print("进入第四关 · 黍！获得权能：画影(冰冻×1)")
                        print(f"当前炸弹：{bomb_count}，冰冻：{freeze_count}，悔棋：{undo_count}，破阵：{punch_count}")
                        print("=" * 50)
                    elif current_level == LevelType.LEVEL_4_SHU:
                        # 进入第五关：解锁播种
                        current_level = LevelType.LEVEL_5_WANG
                        board.reset()
                        bomb_count = 1          # 保留炸弹
                        freeze_count = 1        # 保留冰冻
                        shift_count = 0         # 移位清零（不继承）
                        punch_count = max(punch_count, 1)  # 保留破阵（至少1次）
                        plant_count = 1         # 解锁播种
                        undo_count = undo_count # 保留悔棋
                        game_state = GameState.PLAYER_TURN
                        current_player = BLACK_PLAYER
                        game_over = False
                        winner = EMPTY
                        active_skill = None
                        last_move_row = None
                        last_move_col = None
                        win_cells = []
                        total_turns = 0
                        print("\n" + "=" * 50)
                        print("进入第五关 · 望！获得权能：耕耘(耕耘×1)")
                        print(f"当前炸弹：{bomb_count}，冰冻：{freeze_count}，悔棋：{undo_count}，破阵：{punch_count}，耕耘：{plant_count}")
                        print("=" * 50)
                elif event.key == pygame.K_SPACE and game_state == GameState.ALL_CLEAR and current_level:
                    # 全部通关 → 重新开始第一关
                    is_win_sound_played = False
                    is_lose_sound_played = False
                    current_level = LevelType.LEVEL_1_CHONGYUE
                    board.reset()
                    bomb_count = 0
                    freeze_count = 0
                    undo_count = 3
                    shift_count = 3
                    punch_count = 0
                    plant_count = 0
                    game_state = GameState.PLAYER_TURN
                    current_player = BLACK_PLAYER
                    game_over = False
                    winner = EMPTY
                    active_skill = None
                    last_move_row = None
                    last_move_col = None
                    win_cells = []
                    total_turns = 0
                    print("\n" + "=" * 50)
                    print("全部通关！重新开始第一关。")
                    print("=" * 50)
                elif event.key == pygame.K_SPACE and game_over and current_level:
                    # 空格键重新开始（GAME_OVER 时重置到当前关）
                    is_lose_sound_played = False  # 重置失败音效标志
                    board.reset()
                    # 快棋模式：重置倒计时
                    if game_mode == 'blitz':
                        blitz_turn_start = pygame.time.get_ticks()
                        blitz_remaining_ms = BLITZ_TIME_LIMIT
                    if current_level == LevelType.LEVEL_1_CHONGYUE:
                        bomb_count = 0
                        freeze_count = 0
                        undo_count = 3
                        shift_count = 3
                        punch_count = 0
                        plant_count = 0
                    elif current_level == LevelType.LEVEL_2_NIAN:
                        bomb_count = 0
                        freeze_count = 0
                        undo_count = undo_count
                        shift_count = 0
                        punch_count = 1
                        plant_count = 0
                    elif current_level == LevelType.LEVEL_3_DUSK:
                        bomb_count = 1
                        freeze_count = 0
                        shift_count = 0
                        punch_count = 1
                        plant_count = 0
                    elif current_level == LevelType.LEVEL_4_SHU:
                        bomb_count = 1
                        freeze_count = 1
                        shift_count = 0
                        punch_count = 1
                        plant_count = 0
                    elif current_level == LevelType.LEVEL_5_WANG:  # LEVEL_5_WANG
                        bomb_count = 1
                        freeze_count = 1
                        shift_count = 0
                        punch_count = 1
                        plant_count = 1
                    game_state = GameState.PLAYER_TURN
                    current_player = BLACK_PLAYER
                    game_over = False
                    winner = EMPTY
                    active_skill = None
                    last_move_row = None
                    last_move_col = None
                    win_cells = []
                    total_turns = 0
                    print("\n" + "=" * 50)
                    print("新一局开始！你是黑方，AI 是白方。")
                    print("=" * 50)

            # 鼠标点击事件
            elif event.type == pygame.MOUSEBUTTONDOWN:
                mouse_x, mouse_y = pygame.mouse.get_pos()

                # ---- LEVEL_CLEAR / ALL_CLEAR / GAME_OVER 状态：点击屏幕重新开始 ----
                if game_state == GameState.LEVEL_CLEAR:
                    continue  # 只能用空格键进入下一关，点击无效
                if game_state == GameState.ALL_CLEAR and current_level:
                    is_win_sound_played = False
                    is_lose_sound_played = False
                    current_level = LevelType.LEVEL_1_CHONGYUE
                    board.reset()
                    bomb_count = 0
                    freeze_count = 0
                    undo_count = 3
                    shift_count = 3
                    punch_count = 0
                    plant_count = 0
                    game_state = GameState.PLAYER_TURN
                    current_player = BLACK_PLAYER
                    game_over = False
                    winner = EMPTY
                    active_skill = None
                    last_move_row = None
                    last_move_col = None
                    win_cells = []
                    total_turns = 0
                    print("\n" + "=" * 50)
                    print("全部通关！重新开始第一关。")
                    print("=" * 50)
                    if game_mode == 'blitz':
                        blitz_turn_start = pygame.time.get_ticks()
                        blitz_remaining_ms = BLITZ_TIME_LIMIT
                    continue
                #不用GameState判断，逻辑不统一
                if game_over and current_level:
                    is_lose_sound_played = False  # 重置失败音效标志
                    board.reset()
                    if current_level == LevelType.LEVEL_1_CHONGYUE:
                        bomb_count = 0
                        freeze_count = 0
                        undo_count = 3
                        shift_count = 3
                        punch_count = 0
                        plant_count = 0
                    elif current_level == LevelType.LEVEL_2_NIAN:
                        bomb_count = 0
                        freeze_count = 0
                        shift_count = 0
                        punch_count = 1
                        plant_count = 0
                    elif current_level == LevelType.LEVEL_3_DUSK:
                        bomb_count = 1
                        freeze_count = 0
                        shift_count = 0
                        punch_count = 1
                        plant_count = 0
                    elif current_level == LevelType.LEVEL_4_SHU:
                        bomb_count = 1
                        freeze_count = 1
                        shift_count = 0
                        punch_count = 1
                        plant_count = 0
                    else:  # LEVEL_5_WANG
                        bomb_count = 1
                        freeze_count = 1
                        shift_count = 0
                        punch_count = 1
                        plant_count = 1
                    game_state = GameState.PLAYER_TURN
                    current_player = BLACK_PLAYER
                    game_over = False
                    winner = EMPTY
                    active_skill = None
                    last_move_row = None
                    last_move_col = None
                    win_cells = []
                    total_turns = 0
                    print("\n" + "=" * 50)
                    print("新一局开始！你是黑方，AI 是白方。")
                    print("=" * 50)
                    if game_mode == 'blitz':
                        blitz_turn_start = pygame.time.get_ticks()
                        blitz_remaining_ms = BLITZ_TIME_LIMIT
                    continue

                # ---- 判断是否点击了技能按钮 ----
                clicked_skill = renderer.get_skill_from_pos(mouse_x, mouse_y)

                if clicked_skill is not None:
                    # 只在玩家回合才能使用技能
                    if not constants.IS_MY_TURN:
                        continue

                    if clicked_skill == SkillType.BOMB:
                        if bomb_count > 0:
                            # 选中炸弹技能，等待点击棋盘
                            game_state = GameState.SKILL_SELECT
                            active_skill = SkillType.BOMB
                            print("💣 已选择炸弹技能，请点击棋盘目标位置")
                        else:
                            print("炸弹次数已用完！")

                    elif clicked_skill == SkillType.FREEZE:
                        if freeze_count > 0:
                            # 选中冰冻技能，等待点击棋盘
                            game_state = GameState.SKILL_SELECT
                            active_skill = SkillType.FREEZE
                            print("❄ 已选择冰冻技能，请点击棋盘目标位置")
                        else:
                            print("冰冻次数已用完！")

                    elif clicked_skill == SkillType.UNDO:
                        if undo_count > 0:
                            # 悔棋：立即执行，不需要点棋盘
                            self_undo = board.undo()  # 撤销 AI 的最后一步
                            if self_undo is not None:
                                undo_count -= 1
                                print(f"↩ 悔棋成功！撤销了 AI 的落子 ({self_undo[0]}, {self_undo[1]})")

                                # 再撤销玩家自己的最后一步
                                opp_undo = board.undo()
                                if opp_undo is not None:
                                    print(f"   同时撤销了玩家的落子 ({opp_undo[0]}, {opp_undo[1]})")

                                # 更新最后一手棋坐标
                                if board.history:
                                    last_move_row, last_move_col, _ = board.history[-1]
                                else:
                                    last_move_row, last_move_col = None, None

                                # 回合回到玩家
                                game_state = GameState.PLAYER_TURN
                                current_player = BLACK_PLAYER
                                active_skill = None
                                print(f"   悔棋剩余次数：{undo_count}")
                                if game_mode == 'blitz':
                                    blitz_turn_start = pygame.time.get_ticks()
                                    blitz_remaining_ms = BLITZ_TIME_LIMIT

                                # 音效
                                renderer.play_sound("undo")
                            else:
                                print("没有棋子可以悔棋！")
                        else:
                            print("悔棋次数已用完！")

                    elif clicked_skill == SkillType.SHIFT:
                        # 移位技能：仅第一关重岳可用，立即生效（无差别：黑白皆可）
                        if shift_count > 0 and current_level == LevelType.LEVEL_1_CHONGYUE:
                            # 收集所有已有棋子（黑子+白子）和所有空地
                            all_pieces = []
                            empty_cells = []
                            for r in range(BOARD_SIZE):
                                for c in range(BOARD_SIZE):
                                    if board.grid[r][c] in (BLACK_PLAYER, WHITE_PLAYER):
                                        all_pieces.append((r, c, board.grid[r][c]))
                                    elif board.grid[r][c] == EMPTY and not board.frozen[r][c]:
                                        empty_cells.append((r, c))

                            if all_pieces and empty_cells:
                                from_r, from_c, piece_color = random.choice(all_pieces)
                                to_r, to_c = random.choice(empty_cells)

                                # 执行移位：源变空，目标变该棋子原色
                                board.grid[from_r][from_c] = EMPTY
                                board.grid[to_r][to_c] = piece_color

                                # 更新历史记录
                                board.history = [
                                    h for h in board.history
                                    if not (h[0] == from_r and h[1] == from_c)
                                ]
                                board.history.append((to_r, to_c, piece_color))

                                shift_count -= 1
                                color_name = "黑子" if piece_color == BLACK_PLAYER else "白子"
                                print(f"⇄ 移位成功！{color_name} ({from_r},{from_c}) → ({to_r},{to_c})，剩余次数：{shift_count}")
                                renderer.play_sound("place")
                            else:
                                print("没有可移动的棋子或空地！")
                        else:
                            print("移位次数已用完或不在第一关！")

                    elif clicked_skill == SkillType.PUNCH:
                        if punch_count > 0:
                            # 选中破阵技能，等待点击棋盘
                            game_state = GameState.SKILL_SELECT
                            active_skill = SkillType.PUNCH
                            print("👊 已选择破阵技能，请点击棋盘目标位置（将清除整列棋子）")
                        else:
                            print("破阵次数已用完！")

                    elif clicked_skill == SkillType.PLANT:
                        if plant_count > 0:
                            # 选中耕耘技能，等待点击棋盘空地
                            game_state = GameState.SKILL_SELECT
                            active_skill = SkillType.PLANT
                            print("🌱 已选择耕耘技能，请点击棋盘空地种下种子")
                        else:
                            print("耕耘次数已用完！")

                # ---- 判断是否点击了棋盘 ----
                elif constants.IS_MY_TURN and active_skill is  None:
                    # 正常落子模式
                    cell = renderer.get_cell_from_pos(mouse_x, mouse_y)
                    if cell is not None:
                        row, col = cell
                        if constants.IS_BLACK and game_mode=='net':
                            current_player = BLACK_PLAYER
                        elif not constants.IS_BLACK and game_mode=='net':
                            current_player = WHITE_PLAYER

                        if board.place(row, col, current_player):
                            print(f"玩家落子：({row}, {col})")
                            last_move_row, last_move_col = row, col
                            total_turns += 1  # 回合计数+1
                            # 落子音效
                            renderer.play_sound("place")
                            if game_mode=='net':
                                if net is not None and net._conn is not None:
                                    net.send({
                                        "type": "move",
                                        "row": row,
                                        "col": col,
                                    })

                            # 检查玩家是否获胜
                            win_flag, win_cells = board.check_win(row, col, current_player)
                            if win_flag:
                                print("🎉 游戏结束！")
                                winner = current_player
                                if game_mode == 'pvp' or game_mode == 'net':
                                    # PvP模式：一方获胜 → 游戏结束
                                    game_over = True
                                    game_state = GameState.GAME_OVER
                                else:
                                    # 第五关通关 → ALL_CLEAR，其他关 → LEVEL_CLEAR
                                    if current_level == LevelType.LEVEL_5_WANG:
                                        game_state = GameState.ALL_CLEAR
                                    else:
                                        game_state = GameState.LEVEL_CLEAR

                                if game_mode =='net':
                                    net.send({
                                        "type": "win"
                                    })
                                if not is_win_sound_played:
                                    renderer.play_sound("level_clear")
                                    # 播放 Boss 专属获胜语音
                                    win_sound_key = BOSS_WIN_SOUNDS.get(current_level, "")
                                    if win_sound_key:
                                        renderer.play_sound(win_sound_key)
                                    is_win_sound_played = True
                            else:
                                if game_mode == 'pvp':
                                    # PvP模式：直接切换到另一方回合（两人交替鼠标操作）
                                    game_state = GameState.PLAYER_TURN
                                    if current_player == BLACK_PLAYER:
                                        current_player = WHITE_PLAYER
                                    else:
                                        current_player = BLACK_PLAYER
                                elif game_mode == 'net':
                                    constants.IS_MY_TURN = False
                                    #客机在回合结束时执行枯萎逻辑，主机在回合开始时执行，确保两边枯萎结果统一
                                    if not constants.IS_HOST:
                                        board.wither_seeds()
                                    current_player=constants.IS_BLACK
                                else:
                                    # 切换到 AI 回合
                                    game_state = GameState.AI_TURN
                                    current_player = WHITE_PLAYER
                                    constants.IS_MY_TURN = False
                                # 快棋模式：重置倒计时
                                if game_mode == 'blitz':
                                    blitz_turn_start = pygame.time.get_ticks()
                                    blitz_remaining_ms = BLITZ_TIME_LIMIT

                elif constants.IS_MY_TURN and active_skill is not None:
                    # 技能目标选择模式
                    cell = renderer.get_cell_from_pos(mouse_x, mouse_y)
                    if cell is not None:
                        row, col = cell

                        if active_skill == SkillType.BOMB:
                            # 执行炸弹
                            removed = board.bomb(row, col)
                            bomb_count -= 1
                            print(f"💣 炸弹引爆！({row}, {col}) 及其周围，清除了 {len(removed)} 个棋子")
                            # 炸弹音效
                            renderer.play_sound("bomb")

                            # 炸弹后清除最后落子标记（棋盘已被破坏）
                            last_move_row, last_move_col = None, None

                            # 切换回合
                            constants.IS_MY_TURN = False
                            active_skill = None
                            game_state = GameState.AI_TURN
                            if game_mode == 'blitz':
                                blitz_turn_start = pygame.time.get_ticks()
                                blitz_remaining_ms = BLITZ_TIME_LIMIT
                            #发送技能信息
                            if game_mode=="net":
                                net.send({
                                    "type":"skill",
                                    "row": row,
                                    "col": col,
                                    "name":"BOMB"
                                })
                                if not constants.IS_HOST:
                                    board.wither_seeds()

                        elif active_skill == SkillType.FREEZE:
                            # 执行冰冻
                            if board.freeze_cell(row, col):
                                freeze_count -= 1
                                print(f"❄ 冰冻成功！位置 ({row}, {col}) 已标记为不可落子")
                                # 冰冻音效
                                renderer.play_sound("freeze")
                            else:
                                print(f"❄ 冰冻失败！位置 ({row}, {col}) 已有棋子或已被冰冻")

                            # 切换回合
                            constants.IS_MY_TURN = False
                            active_skill = None
                            game_state = GameState.AI_TURN
                            if game_mode == 'blitz':
                                blitz_turn_start = pygame.time.get_ticks()
                                blitz_remaining_ms = BLITZ_TIME_LIMIT
                            # 发送技能信息
                            if game_mode == "net":
                                net.send({
                                    "type": "skill",
                                    "row": row,
                                    "col": col,
                                    "name": "FREEZE"
                                })
                                if not constants.IS_HOST:
                                    board.wither_seeds()

                        elif active_skill == SkillType.PUNCH:
                            # 破阵：消除选中格所在整列的所有棋子（黑白皆可，种子也可清除）
                            removed = []
                            for r in range(BOARD_SIZE):
                                if board.grid[r][col] in (BLACK_PLAYER, WHITE_PLAYER, SEED):
                                    removed.append((r, col, board.grid[r][col]))
                                    board.grid[r][col] = EMPTY
                                    board.seed_timers.pop((r, col), None)
                            if removed:
                                removed_set = {(r, c) for r, c, _ in removed}
                                board.history = [h for h in board.history if (h[0], h[1]) not in removed_set]
                            punch_count -= 1
                            print(f"👊 破阵！清除了第 {col} 列 {len(removed)} 个棋子/种子，剩余次数：{punch_count}")
                            renderer.play_sound("punch")

                            # 清除最后落子标记（棋盘已被破坏）
                            last_move_row, last_move_col = None, None

                            # 切换回合
                            constants.IS_MY_TURN = False
                            active_skill = None
                            game_state = GameState.AI_TURN
                            if game_mode == 'blitz':
                                blitz_turn_start = pygame.time.get_ticks()
                                blitz_remaining_ms = BLITZ_TIME_LIMIT
                            # 发送技能信息
                            if game_mode == "net":
                                net.send({
                                    "type": "skill",
                                    "row": row,
                                    "col": col,
                                    "name": "PUNCH"
                                })
                                if not constants.IS_HOST:
                                    board.wither_seeds()

                        elif active_skill == SkillType.PLANT:
                            # 耕耘：在空地种下一颗种子(SEED=3)
                            if board.plant_seed(row, col):
                                plant_count -= 1
                                print(f"🌱 耕耘成功！位置 ({row}, {col}) 已种下种子（寿命10回合），剩余次数：{plant_count}")
                                renderer.play_sound("plant")
                            else:
                                print(f"🌱 耕耘失败！位置 ({row}, {col}) 不是空地")

                            # 切换回合
                            constants.IS_MY_TURN = False
                            active_skill = None
                            game_state = GameState.AI_TURN
                            if game_mode == 'blitz':
                                blitz_turn_start = pygame.time.get_ticks()
                                blitz_remaining_ms = BLITZ_TIME_LIMIT
                            # 发送技能信息
                            if game_mode == "net":
                                net.send({
                                    "type": "skill",
                                    "row": row,
                                    "col": col,
                                    "name": "PLANT"
                                })
                                if not constants.IS_HOST:
                                    board.wither_seeds()

        #  处理网络消息：一次性取完队列里所有消息
        if net is not None:
            while not net.msg_queue.empty():
                msg = net.msg_queue.get()  # 从队列取出一条消息

                # 根据消息类型执行对应逻辑
                if msg["type"] == "move":
                    # 对方落子：更新本地棋盘
                    row, col = msg["row"], msg["col"]
                    if not constants.IS_BLACK and game_mode == 'net':
                        current_player = BLACK_PLAYER
                    elif  constants.IS_BLACK and game_mode == 'net':
                        current_player = WHITE_PLAYER
                    board.place(row, col,current_player)
                    last_move_row,last_move_col = row, col
                    # 切换到己方回合
                    constants.IS_MY_TURN = True
                    if constants.IS_HOST:
                        # 种子蔓延 + 枯萎衰老（AI回合结束时执行）（仅主机执行该段代码，然后将结果发送到客机保证蔓延结果统一）
                        #蔓延结果发送暂时使用耕种技能的消息发送，游戏内表现完全一致仅控制台输出有歧义
                        newly_spread = board.spread_seeds()
                        if newly_spread:
                            for i in range(len(newly_spread)):
                                net.send({
                                    "type": "skill",
                                    "row":newly_spread[i][0],
                                    "col":newly_spread[i][1],
                                    "name":"PLANT"
                                })
                        board.wither_seeds()
                        if newly_spread:
                            print(f"🌿 种子蔓延！新增 {len(newly_spread)} 颗种子：{newly_spread}")
                elif msg["type"]=="win":
                    print("🤣 游戏结束！你输了")

                    # PvP模式：一方获胜 → 游戏结束
                    game_over = True
                    game_state = GameState.GAME_OVER

                    # 第五关通关 → ALL_CLEAR，其他关 → LEVEL_CLEAR
                    if current_level == LevelType.LEVEL_5_WANG:
                        game_state = GameState.ALL_CLEAR
                    else:
                        game_state = GameState.LEVEL_CLEAR

                    if not is_win_sound_played:
                        renderer.play_sound("level_clear")
                        # 播放 Boss 专属获胜语音
                        win_sound_key = BOSS_WIN_SOUNDS.get(current_level, "")
                        if win_sound_key:
                            renderer.play_sound(win_sound_key)
                        is_win_sound_played = True
                elif msg["type"]=="skill":
                    print(f"敌人技能！{msg["name"]}")
                    row,col=msg["row"],msg["col"]
                    if msg["name"]== "BOMB":
                        # 执行炸弹
                        removed = board.bomb(row, col)
                        print(f"💣 炸弹引爆！({row}, {col}) 及其周围，清除了 {len(removed)} 个棋子")
                        # 炸弹音效
                        renderer.play_sound("bomb")

                        # 炸弹后清除最后落子标记（棋盘已被破坏）
                        last_move_row, last_move_col = None, None
                        # 切换回合
                        constants.IS_MY_TURN = True
                        active_skill = None
                        if constants.IS_HOST:
                            # 种子蔓延 + 枯萎衰老（AI回合结束时执行）（仅主机执行该段代码，然后将结果发送到客机保证蔓延结果统一）
                            newly_spread = board.spread_seeds()
                            if newly_spread:
                                for i in range(len(newly_spread)):
                                    net.send({
                                        "type": "skill",
                                        "row": newly_spread[i][0],
                                        "col": newly_spread[i][1],
                                        "name": "PLANT"
                                    })
                            board.wither_seeds()
                            if newly_spread:
                                print(f"🌿 种子蔓延！新增 {len(newly_spread)} 颗种子：{newly_spread}")



                    elif msg["name"] == "FREEZE":
                        # 执行冰冻
                        if board.freeze_cell(row, col):
                            print(f"❄ 冰冻成功！位置 ({row}, {col}) 已标记为不可落子")
                            # 冰冻音效
                            renderer.play_sound("freeze")
                        else:
                            print(f"❄ 冰冻失败！位置 ({row}, {col}) 已有棋子或已被冰冻")
                         # 切换回合
                        constants.IS_MY_TURN = True
                        active_skill = None
                        if constants.IS_HOST:
                            # 种子蔓延 + 枯萎衰老（AI回合结束时执行）（仅主机执行该段代码，然后将结果发送到客机保证蔓延结果统一）
                            newly_spread = board.spread_seeds()
                            if newly_spread:
                                for i in range(len(newly_spread)):
                                    net.send({
                                        "type": "skill",
                                        "row": newly_spread[i][0],
                                        "col": newly_spread[i][1],
                                        "name": "PLANT"
                                    })
                            board.wither_seeds()
                            if newly_spread:
                                print(f"🌿 种子蔓延！新增 {len(newly_spread)} 颗种子：{newly_spread}")


                    elif msg["name"] == "PUNCH":
                        # 破阵：消除选中格所在整列的所有棋子（黑白皆可，种子也可清除）
                        removed = []
                        for r in range(BOARD_SIZE):
                            if board.grid[r][col] in (BLACK_PLAYER, WHITE_PLAYER, SEED):
                                removed.append((r, col, board.grid[r][col]))
                                board.grid[r][col] = EMPTY
                                board.seed_timers.pop((r, col), None)
                        if removed:
                            removed_set = {(r, c) for r, c, _ in removed}
                            board.history = [h for h in board.history if (h[0], h[1]) not in removed_set]
                        print(f"👊 破阵！清除了第 {col} 列 {len(removed)} 个棋子/种子，剩余次数：{punch_count}")
                        renderer.play_sound("punch")

                        # 清除最后落子标记（棋盘已被破坏）
                        last_move_row, last_move_col = None, None
                        # 切换回合
                        constants.IS_MY_TURN = True
                        active_skill = None
                        if constants.IS_HOST:
                            # 种子蔓延 + 枯萎衰老（AI回合结束时执行）（仅主机执行该段代码，然后将结果发送到客机保证蔓延结果统一）
                            newly_spread = board.spread_seeds()
                            if newly_spread:
                                for i in range(len(newly_spread)):
                                    net.send({
                                        "type": "skill",
                                        "row": newly_spread[i][0],
                                        "col": newly_spread[i][1],
                                        "name": "PLANT"
                                    })
                            board.wither_seeds()
                            if newly_spread:
                                print(f"🌿 种子蔓延！新增 {len(newly_spread)} 颗种子：{newly_spread}")


                    elif msg["name"] == "PLANT":
                        # 耕耘：在空地种下一颗种子(SEED=3)
                        if board.plant_seed(row, col):
                            print(f"🌱 耕耘成功！位置 ({row}, {col}) 已种下种子（寿命10回合），剩余次数：{plant_count}")
                            renderer.play_sound("plant")
                        else:
                            print(f"🌱 耕耘失败！位置 ({row}, {col}) 不是空地")
                        # 切换回合
                        constants.IS_MY_TURN = True
                        active_skill = None
                        if constants.IS_HOST:
                            # 种子蔓延 + 枯萎衰老（AI回合结束时执行）（仅主机执行该段代码，然后将结果发送到客机保证蔓延结果统一）
                            newly_spread = board.spread_seeds()
                            if newly_spread:
                                for i in range(len(newly_spread)):
                                    net.send({
                                        "type": "skill",
                                        "row": newly_spread[i][0],
                                        "col": newly_spread[i][1],
                                        "name": "PLANT"
                                    })
                            board.wither_seeds()
                            if newly_spread:
                                print(f"🌿 种子蔓延！新增 {len(newly_spread)} 颗种子：{newly_spread}")


        # ================================================
        # AI 回合（自动落子，不需要等事件）
        # ================================================
        if not game_over and game_state == GameState.AI_TURN and not (game_mode=='pvp'or game_mode=='net'):
            # ★ 体验优化：先刷新屏幕让玩家看到自己的棋子
            renderer.draw_board(current_level)
            renderer.draw_frozen(board.frozen)
            renderer.draw_all_pieces(board.grid)
            if last_move_row is not None:
                renderer.draw_last_move_highlight(last_move_row, last_move_col)
            renderer.draw_sidebar(game_state, current_player,
                                  bomb_count, freeze_count, undo_count,
                                  active_skill, current_level, game_over, winner,
                                  shift_count, punch_count, plant_count)
            pygame.display.flip()

            # ★ 模拟 AI 思考延迟（600ms），增强真实感 + 错开音效
            pygame.time.delay(700)

            # AI 计算最佳落子
            ai_row, ai_col = ai.get_best_move()

            if board.place(ai_row, ai_col, WHITE_PLAYER):
                print(f"AI(白方) 落子：({ai_row}, {ai_col})")
                last_move_row, last_move_col = ai_row, ai_col
                total_turns += 1  # 回合计数+1
                # AI 落子音效
                renderer.play_sound("place")
                constants.IS_MY_TURN = True
                # 快棋模式：重置倒计时
                if game_mode == 'blitz':
                    blitz_turn_start = pygame.time.get_ticks()
                    blitz_remaining_ms = BLITZ_TIME_LIMIT

                # 检查 AI 是否获胜
                win_flag, win_cells = board.check_win(ai_row, ai_col, WHITE_PLAYER)
                if win_flag:
                    print("😞 AI(白方)获胜！")
                    game_over = True
                    winner = WHITE_PLAYER
                    game_state = GameState.GAME_OVER
                    if not is_lose_sound_played:
                        renderer.play_sound("lose")
                        # 播放 Boss 专属失败语音
                        lose_sound_key = BOSS_LOSE_SOUNDS.get(current_level, "")
                        if lose_sound_key:
                            renderer.play_sound(lose_sound_key)
                        is_lose_sound_played = True
                else:
                    # ---- 第一关环境系统：重岳【武极】震碎随机行列 ----
                    if current_level == LevelType.LEVEL_1_CHONGYUE and total_turns % 3 == 0:
                        try:
                            # 随机选择行或列（0=行, 1=列）
                            if random.choice([0, 1]) == 0:
                                target_row = random.randint(0, BOARD_SIZE - 1)
                                target_col = -1
                                removed_count = 0
                                for c in range(BOARD_SIZE):
                                    if board.grid[target_row][c] in (BLACK_PLAYER, WHITE_PLAYER, SEED):
                                        board.grid[target_row][c] = EMPTY
                                        board.seed_timers.pop((target_row, c), None)
                                        removed_count += 1
                                direction_name = f"第 {target_row} 行"
                            else:
                                target_row = -1
                                target_col = random.randint(0, BOARD_SIZE - 1)
                                removed_count = 0
                                for r in range(BOARD_SIZE):
                                    if board.grid[r][target_col] in (BLACK_PLAYER, WHITE_PLAYER, SEED):
                                        board.grid[r][target_col] = EMPTY
                                        board.seed_timers.pop((r, target_col), None)
                                        removed_count += 1
                                direction_name = f"第 {target_col} 列"

                            if removed_count > 0:
                                # 清理历史中被震碎的棋子
                                if target_row >= 0:
                                    removed_set = {(target_row, c) for c in range(BOARD_SIZE)}
                                else:
                                    removed_set = {(r, target_col) for r in range(BOARD_SIZE)}
                                board.history = [h for h in board.history if (h[0], h[1]) not in removed_set]
                                last_move_row, last_move_col = None, None

                                print(f"👊 重岳震碎了{direction_name}！清除了 {removed_count} 个棋子/种子")

                                # ---- 视觉反馈 ----
                                renderer.play_sound("punch")

                                renderer.draw_board(current_level)
                                renderer.draw_frozen(board.frozen)
                                renderer.draw_all_pieces(board.grid)
                                if last_move_row is not None:
                                    renderer.draw_last_move_highlight(last_move_row, last_move_col)
                                renderer.draw_sidebar(game_state, current_player,
                                                      bomb_count, freeze_count, undo_count,
                                                      active_skill, current_level, game_over, winner,
                                                      shift_count, punch_count, plant_count)

                                # 红色高亮矩形覆盖整行或整列
                                if target_row >= 0:
                                    flash_overlay = pygame.Surface((BOARD_PX + CELL_SIZE, CELL_SIZE), pygame.SRCALPHA)
                                    flash_overlay.fill((255, 50, 50, 160))
                                    flash_x = MARGIN - CELL_SIZE // 2
                                    flash_y = MARGIN + target_row * CELL_SIZE - CELL_SIZE // 2
                                    renderer.screen.blit(flash_overlay, (flash_x, flash_y))
                                else:
                                    flash_overlay = pygame.Surface((CELL_SIZE, BOARD_PX + CELL_SIZE), pygame.SRCALPHA)
                                    flash_overlay.fill((255, 50, 50, 160))
                                    flash_x = MARGIN + target_col * CELL_SIZE - CELL_SIZE // 2
                                    flash_y = MARGIN - CELL_SIZE // 2
                                    renderer.screen.blit(flash_overlay, (flash_x, flash_y))

                                # 屏幕中央提示
                                warning_text = "👊 重岳震碎了阵型！"
                                warning_surface = renderer.big_font.render(warning_text, True, (255, 80, 80))
                                warning_rect = warning_surface.get_rect(center=(WIDTH // 2, 36))
                                for dx, dy in [(-1, -1), (-1, 1), (1, -1), (1, 1)]:
                                    shadow = renderer.big_font.render(warning_text, True, (0, 0, 0))
                                    renderer.screen.blit(shadow, (warning_rect.x + dx, warning_rect.y + dy))
                                renderer.screen.blit(warning_surface, warning_rect)

                                pygame.display.flip()
                                pygame.time.delay(800)
                        except Exception as e:
                            print(f"[重岳天灾] 异常被捕获，防止循环中断：{e}")

                    # ---- 第二关环境系统：天灾 ----
                    if current_level == LevelType.LEVEL_2_NIAN and total_turns % 6 == 0:
                        # 找出所有空坐标
                        empty_cells = []
                        for r in range(BOARD_SIZE):
                            for c in range(BOARD_SIZE):
                                if board.grid[r][c] == EMPTY:
                                    empty_cells.append((r, c))
                        if empty_cells:
                            disaster_r, disaster_c = random.choice(empty_cells)
                            try:
                                board.bomb(disaster_r, disaster_c)
                                print(f"⚡ 天灾降临！位置 ({disaster_r}, {disaster_c}) 及其周围棋子被清除")
                                last_move_row, last_move_col = None, None

                                # ---- 天灾视觉反馈 ----
                                renderer.play_sound("bomb")

                                # 绘制当前棋盘作为底图
                                renderer.draw_board(current_level)
                                renderer.draw_frozen(board.frozen)
                                renderer.draw_all_pieces(board.grid)
                                if last_move_row is not None:
                                    renderer.draw_last_move_highlight(last_move_row, last_move_col)
                                renderer.draw_sidebar(game_state, current_player,
                                                      bomb_count, freeze_count, undo_count,
                                                      active_skill, current_level, game_over, winner,
                                                      shift_count, punch_count, plant_count)

                                # 红色半透明遮罩覆盖 3x3 轰炸范围
                                disaster_overlay = pygame.Surface((CELL_SIZE * 3, CELL_SIZE * 3), pygame.SRCALPHA)
                                disaster_overlay.fill((255, 50, 50, 160))  # 半透明红
                                overlay_x = MARGIN + (disaster_c - 1) * CELL_SIZE
                                overlay_y = MARGIN + (disaster_r - 1) * CELL_SIZE
                                renderer.screen.blit(disaster_overlay, (overlay_x, overlay_y))

                                # 红色警示文字
                                warning_text = "🔥 年降下了天灾！"
                                warning_surface = renderer.big_font.render(warning_text, True, (255, 60, 60))
                                warning_rect = warning_surface.get_rect(center=(WIDTH // 2, 36))
                                # 文字描边让它在各种背景上都可见
                                for dx, dy in [(-1, -1), (-1, 1), (1, -1), (1, 1)]:
                                    shadow = renderer.big_font.render(warning_text, True, (0, 0, 0))
                                    renderer.screen.blit(shadow, (warning_rect.x + dx, warning_rect.y + dy))
                                renderer.screen.blit(warning_surface, warning_rect)

                                pygame.display.flip()
                                pygame.time.delay(800)
                            except Exception:
                                pass  # 避免异常导致整个循环崩溃

                    # ---- 第三关环境系统：墨汁冰冻 ----
                    if current_level == LevelType.LEVEL_3_DUSK and total_turns % 4 == 0:
                        empty_cells = []
                        for r in range(BOARD_SIZE):
                            for c in range(BOARD_SIZE):
                                if board.grid[r][c] == EMPTY and not board.frozen[r][c]:
                                    empty_cells.append((r, c))
                        if empty_cells:
                            freeze_r, freeze_c = random.choice(empty_cells)
                            if board.freeze_cell(freeze_r, freeze_c):
                                print(f"❄ 墨汁冰冻！位置 ({freeze_r}, {freeze_c}) 已被冻结")

                                # ---- 冰冻视觉反馈 ----
                                renderer.play_sound("freeze")

                                renderer.draw_board(current_level)
                                renderer.draw_frozen(board.frozen)
                                renderer.draw_all_pieces(board.grid)
                                if last_move_row is not None:
                                    renderer.draw_last_move_highlight(last_move_row, last_move_col)
                                renderer.draw_sidebar(game_state, current_player,
                                                      bomb_count, freeze_count, undo_count,
                                                      active_skill, current_level, game_over, winner,
                                                      shift_count, punch_count, plant_count)

                                # 浅蓝色闪烁高亮覆盖被冻结的格子
                                fx, fy = renderer.get_pixel_from_cell(freeze_r, freeze_c)
                                half = CELL_SIZE // 2
                                flash_overlay = pygame.Surface((CELL_SIZE, CELL_SIZE), pygame.SRCALPHA)
                                flash_overlay.fill((100, 180, 255, 180))  # 浅蓝半透明
                                renderer.screen.blit(flash_overlay, (fx - half, fy - half))

                                # 警示文字
                                freeze_text = "❄ 夕冻结了棋盘！"
                                freeze_surface = renderer.big_font.render(freeze_text, True, (120, 200, 255))
                                freeze_rect = freeze_surface.get_rect(center=(WIDTH // 2, 36))
                                for dx, dy in [(-1, -1), (-1, 1), (1, -1), (1, 1)]:
                                    shadow = renderer.big_font.render(freeze_text, True, (0, 0, 0))
                                    renderer.screen.blit(shadow, (freeze_rect.x + dx, freeze_rect.y + dy))
                                renderer.screen.blit(freeze_surface, freeze_rect)

                                pygame.display.flip()
                                pygame.time.delay(800)

                    # ---- 第四关环境系统：黍的【耕耘】播种 + 种子蔓延 + 枯萎 ----
                    if current_level == LevelType.LEVEL_4_SHU :
                        # 每4回合播撒一颗种子
                        if total_turns % 4 == 0:
                            empty_cells = board.get_empty_cells()
                            if empty_cells:
                                seed_r, seed_c = random.choice(empty_cells)
                                if board.plant_seed(seed_r, seed_c):
                                    print(f"🌱 黍耕耘播撒了生机！位置 ({seed_r}, {seed_c})（寿命4回合）")

                                    # ---- 耕耘视觉反馈 ----
                                    renderer.play_sound("plant")

                                    renderer.draw_board(current_level)
                                    renderer.draw_frozen(board.frozen)
                                    renderer.draw_all_pieces(board.grid)
                                    if last_move_row is not None:
                                        renderer.draw_last_move_highlight(last_move_row, last_move_col)
                                    renderer.draw_sidebar(game_state, current_player,
                                                          bomb_count, freeze_count, undo_count,
                                                          active_skill, current_level, game_over, winner,
                                                          shift_count, punch_count, plant_count)

                                    # 绿色半透明高亮覆盖播种格
                                    sx, sy = renderer.get_pixel_from_cell(seed_r, seed_c)
                                    half = CELL_SIZE // 2
                                    seed_flash = pygame.Surface((CELL_SIZE, CELL_SIZE), pygame.SRCALPHA)
                                    seed_flash.fill((80, 220, 80, 180))  # 绿色半透明
                                    renderer.screen.blit(seed_flash, (sx - half, sy - half))

                                    # 屏幕中央提示
                                    plant_text = "🌱 黍耕耘播撒了生机！"
                                    plant_surface = renderer.big_font.render(plant_text, True, (120, 240, 80))
                                    plant_rect = plant_surface.get_rect(center=(WIDTH // 2, 36))
                                    for dx, dy in [(-1, -1), (-1, 1), (1, -1), (1, 1)]:
                                        shadow = renderer.big_font.render(plant_text, True, (0, 0, 0))
                                        renderer.screen.blit(shadow, (plant_rect.x + dx, plant_rect.y + dy))
                                    renderer.screen.blit(plant_surface, plant_rect)

                                    pygame.display.flip()
                                    pygame.time.delay(800)

                    # ---- 第五关：玩家耕耘的种子也会蔓延 + 枯萎（AI回合结束时） ----
                    if current_level == LevelType.LEVEL_5_WANG:
                        newly_spread = board.spread_seeds()
                        if newly_spread:
                            print(f"🌿 种子蔓延！新增 {len(newly_spread)} 颗种子（寿命4回合）：{newly_spread}")

                    # ---- 第五关专属机制：望的【天道抹除】（无差别，每5回合触发） ----
                    if current_level == LevelType.LEVEL_5_WANG and total_turns % 5 == 0:
                        # 扫描所有已有棋子（黑子+白子，无差别）
                        all_pieces = []
                        for r in range(BOARD_SIZE):
                            for c in range(BOARD_SIZE):
                                if board.grid[r][c] in (BLACK_PLAYER, WHITE_PLAYER):
                                    all_pieces.append((r, c))

                        if all_pieces:
                            # 随机抽取最多3颗棋子抹除
                            num_remove = min(4, len(all_pieces))
                            removed_cells = random.sample(all_pieces, num_remove)

                            for rr, rc in removed_cells:
                                board.grid[rr][rc] = EMPTY
                                board.seed_timers.pop((rr, rc), None)

                            # 从历史中移除被抹除的棋子
                            removed_set = set(removed_cells)
                            board.history = [h for h in board.history
                                             if (h[0], h[1]) not in removed_set]

                            print(f"👁️ 望施展天道抹除！抹除了 {num_remove} 颗棋子：{removed_cells}")
                            renderer.play_sound("capture")

                            # ---- 视觉反馈 ----
                            renderer.draw_board(current_level)
                            renderer.draw_frozen(board.frozen)
                            renderer.draw_all_pieces(board.grid)
                            if last_move_row is not None:
                                renderer.draw_last_move_highlight(last_move_row, last_move_col)
                            renderer.draw_sidebar(game_state, current_player,
                                                  bomb_count, freeze_count, undo_count,
                                                  active_skill, current_level, game_over, winner,
                                                  shift_count, punch_count, plant_count)

                            # 在被抹除的格子上闪烁红色高亮
                            for rr, rc in removed_cells:
                                rx, ry = renderer.get_pixel_from_cell(rr, rc)
                                half = CELL_SIZE // 2
                                red_flash = pygame.Surface((CELL_SIZE, CELL_SIZE), pygame.SRCALPHA)
                                red_flash.fill((255, 50, 50, 180))  # 半透明红
                                renderer.screen.blit(red_flash, (rx - half, ry - half))

                            # 屏幕中央提示
                            capture_text = "👁️ 望抹除了棋盘上的棋子！"
                            capture_surface = renderer.big_font.render(capture_text, True, (255, 80, 80))
                            capture_rect = capture_surface.get_rect(center=(WIDTH // 2, 36))
                            for dx, dy in [(-1, -1), (-1, 1), (1, -1), (1, 1)]:
                                shadow = renderer.big_font.render(capture_text, True, (0, 0, 0))
                                renderer.screen.blit(shadow, (capture_rect.x + dx, capture_rect.y + dy))
                            renderer.screen.blit(capture_surface, capture_rect)

                            pygame.display.flip()
                            pygame.time.delay(800)

                            # 更新最后一手棋标记
                            if board.history:
                                last_move_row, last_move_col, _ = board.history[-1]
                            else:
                                last_move_row, last_move_col = None, None

                    # 切换回玩家回合
                    game_state = GameState.PLAYER_TURN
                    current_player = BLACK_PLAYER
                    # 种子蔓延 + 枯萎衰老（AI回合结束时执行
                    newly_spread = board.spread_seeds()
                    board.wither_seeds()
                    if newly_spread:
                        print(f"🌿 种子蔓延！新增 {len(newly_spread)} 颗种子：{newly_spread}")





        # ================================================
        # 绘制
        # ================================================
        renderer.draw_board(current_level)           # 棋盘网格 + 背景图 + 面板背景
        renderer.draw_frozen(board.frozen)          # 冰冻标记（半透明蓝块）
        renderer.draw_all_pieces(board.grid)        # 所有棋子
        if game_mode=="blitz" and not game_over and game_state==GameState.PLAYER_TURN:
            renderer.draw_timer(blitz_remaining_ms)
        elif game_mode=="blitz" and not game_over and game_state==GameState.AI_TURN:
            renderer.draw_timer(4999)

        # 关卡通关/游戏结束：绘制获胜连线高亮
        if (game_state in (GameState.LEVEL_CLEAR, GameState.ALL_CLEAR) or game_over) and win_cells:
            renderer.draw_win_highlight(win_cells)
        # 非结束状态：最后一手棋高亮标记
        elif last_move_row is not None:
            renderer.draw_last_move_highlight(last_move_row, last_move_col)

        # 侧边栏（Boss立绘、关卡名、技能按钮、状态信息）
        renderer.draw_sidebar(game_state, current_player,
                              bomb_count, freeze_count, undo_count,
                              active_skill, current_level, game_over, winner,
                              shift_count, punch_count, plant_count)

        # ---- 技能释放范围随动瞄准提示 ----
        if game_state == GameState.SKILL_SELECT and active_skill is not None:
            mouse_x, mouse_y = pygame.mouse.get_pos()
            cell = renderer.get_cell_from_pos(mouse_x, mouse_y)
            if cell is not None:
                aim_row, aim_col = cell
                if active_skill == SkillType.BOMB:
                    # 炸弹：3x3 红色半透明高亮覆盖
                    aim_overlay = pygame.Surface((CELL_SIZE * 3, CELL_SIZE * 3), pygame.SRCALPHA)
                    aim_overlay.fill((255, 50, 50, 100))  # 半透明红
                    ox = MARGIN + (aim_col - 1) * CELL_SIZE
                    oy = MARGIN + (aim_row - 1) * CELL_SIZE
                    renderer.screen.blit(aim_overlay, (ox, oy))
                    # 3x3 红色边框
                    border_rect = pygame.Rect(ox, oy, CELL_SIZE * 3, CELL_SIZE * 3)
                    pygame.draw.rect(renderer.screen, (255, 80, 80), border_rect, 2)
                elif active_skill == SkillType.FREEZE:
                    # 冰冻：1x1 蓝色半透明高亮框
                    ax, ay = renderer.get_pixel_from_cell(aim_row, aim_col)
                    half = CELL_SIZE // 2
                    aim_freeze = pygame.Surface((CELL_SIZE, CELL_SIZE), pygame.SRCALPHA)
                    aim_freeze.fill((100, 180, 255, 120))  # 半透明蓝
                    renderer.screen.blit(aim_freeze, (ax - half, ay - half))
                    # 蓝色边框
                    freeze_border = pygame.Rect(ax - half, ay - half, CELL_SIZE, CELL_SIZE)
                    pygame.draw.rect(renderer.screen, (120, 200, 255), freeze_border, 2)
                elif active_skill == SkillType.PUNCH:
                    # 破阵：高亮整列（红色半透明长条）
                    aim_col = aim_col
                    punch_overlay = pygame.Surface((CELL_SIZE, BOARD_PX + CELL_SIZE), pygame.SRCALPHA)
                    punch_overlay.fill((255, 80, 50, 120))  # 橙红半透明
                    px = MARGIN + aim_col * CELL_SIZE - CELL_SIZE // 2
                    py = MARGIN - CELL_SIZE // 2
                    renderer.screen.blit(punch_overlay, (px, py))
                    # 橙色边框
                    punch_border = pygame.Rect(px, py, CELL_SIZE, BOARD_PX + CELL_SIZE)
                    pygame.draw.rect(renderer.screen, (255, 120, 60), punch_border, 2)
                elif active_skill == SkillType.PLANT:
                    # 耕耘：高亮1x1绿色半透明（仅空地有效）
                    ax, ay = renderer.get_pixel_from_cell(aim_row, aim_col)
                    half = CELL_SIZE // 2
                    if board.grid[aim_row][aim_col] == EMPTY:
                        aim_plant = pygame.Surface((CELL_SIZE, CELL_SIZE), pygame.SRCALPHA)
                        aim_plant.fill((80, 220, 80, 120))  # 绿色半透明
                    else:
                        aim_plant = pygame.Surface((CELL_SIZE, CELL_SIZE), pygame.SRCALPHA)
                        aim_plant.fill((255, 50, 50, 120))  # 红色表示不可播种
                    renderer.screen.blit(aim_plant, (ax - half, ay - half))
                    # 绿色边框
                    plant_border = pygame.Rect(ax - half, ay - half, CELL_SIZE, CELL_SIZE)
                    pygame.draw.rect(renderer.screen, (120, 240, 80), plant_border, 2)

        # 关卡通关弹窗
        if game_state == GameState.LEVEL_CLEAR:
            renderer.draw_level_clear_overlay(current_level)
        elif game_state == GameState.ALL_CLEAR:
            renderer.draw_level_clear_overlay(current_level, all_clear=True)
        # 游戏结束弹窗
        elif game_over:
            renderer.draw_game_over_overlay(winner, current_level)

        # 刷新屏幕
        pygame.display.flip()
        clock.tick(60)

    # 12. 退出
    # 停止 BGM
    try:
        pygame.mixer.music.stop()
    except pygame.error:
        pass
    pygame.quit()
    sys.exit()


# ============================================================
# 程序入口
# ============================================================

if __name__ == "__main__":
    main()

#python -m PyInstaller -F --add-data "assets;assets" main.py 打包指令（含控制台）