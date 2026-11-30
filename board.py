"""棋盘状态与技能环境规则。"""

import random

from constants import *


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
            self.history = [history_entry for history_entry in self.history if (history_entry[0], history_entry[1]) not in removed_set]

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
        newly_spread = []
        # 先收集当前所有种子坐标
        seed_cells = []
        for r in range(self.size):
            for c in range(self.size):
                if self.grid[r][c] == SEED:
                    seed_cells.append((r, c))

        # 四方向偏移
        direction_offsets = [(-1, 0), (1, 0), (0, -1), (0, 1)]

        # 蔓延生长
        for seed_row, seed_col in seed_cells:
            if random.random() < 0.35:
                random.shuffle(direction_offsets)
                for dr, dc in direction_offsets:
                    neighbor_row, neighbor_col = seed_row + dr, seed_col + dc
                    if 0 <= neighbor_row < self.size and 0 <= neighbor_col < self.size:
                        if self.grid[neighbor_row][neighbor_col] == EMPTY:
                            self.grid[neighbor_row][neighbor_col] = SEED
                            self.seed_timers[(neighbor_row, neighbor_col)] = 5  # 新蔓延种子独立寿命
                            newly_spread.append((neighbor_row, neighbor_col))
                            break  # 每个种子最多蔓延一格


        return newly_spread

#从spread_seeds函数中独立，从而实现种子蔓延由主机统一状态而枯萎状态各自更新
    def wither_seeds(self):
        withered_seed_cells = []
        for (seed_row, seed_col) in list(self.seed_timers.keys()):
            self.seed_timers[(seed_row, seed_col)] -= 1
            if self.seed_timers[(seed_row, seed_col)] <= 0:
                # 枯萎消失
                if self.grid[seed_row][seed_col] == SEED:
                    self.grid[seed_row][seed_col] = EMPTY
                del self.seed_timers[(seed_row, seed_col)]
                withered_seed_cells.append((seed_row, seed_col))

        if withered_seed_cells:
            print(f"🍂 种子枯萎！{len(withered_seed_cells)} 颗种子消失了：{withered_seed_cells}")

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

