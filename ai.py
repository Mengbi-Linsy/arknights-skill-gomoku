"""贪心五子棋 AI。"""

from board import Board
from constants import *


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
        forward_count = 0       # 连续同色子数
        forward_end_open = False    # 正方向末端是否开放（空位）

        for step in range(1, 5):
            r = row + dr * step
            c = col + dc * step
            if 0 <= r < self.board.size and 0 <= c < self.board.size:
                if self.board.grid[r][c] == player:
                    forward_count += 1
                elif self.board.grid[r][c] == EMPTY:
                    forward_end_open = True
                    break
                else:
                    # 遇到对方棋子，被封堵
                    break
            else:
                # 出界，被封堵
                break

        # 向反方向扫描
        backward_count = 0       # 反方向连续同色子数
        backward_end_open = False    # 反方向末端是否开放（空位）

        for step in range(1, 5):
            r = row - dr * step
            c = col - dc * step
            if 0 <= r < self.board.size and 0 <= c < self.board.size:
                if self.board.grid[r][c] == player:
                    backward_count += 1
                elif self.board.grid[r][c] == EMPTY:
                    backward_end_open = True
                    break
                else:
                    break
            else:
                break

        # 总连子数（包含落子位置本身）
        total_count = forward_count + backward_count + 1
        # 开放端数量：两端都开放 = 2，一端开放 = 1，都不开放 = 0
        open_ends = (1 if forward_end_open else 0) + (1 if backward_end_open else 0)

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

