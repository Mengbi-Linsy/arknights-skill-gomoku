# 技能五子棋 - 开发计划

---

## 一、项目概览

使用 Python + pygame 实现一个 15×15 的五子棋游戏，支持玩家 vs AI 对战，并引入三种特殊技能。项目拆分为 **2 个文件**：

| 文件 | 职责 |
|------|------|
| `constants.py` | 所有常量定义（颜色、尺寸、枚举等） |
| `main.py` | 核心逻辑 + 图形界面 + 游戏主循环 |

---

## 二、数据结构设计

### 2.1 棋盘状态

```python
# 15x15 二维列表，0=空, 1=黑子(玩家), 2=白子(AI)
board: list[list[int]]   # board[row][col]

# 冰冻标记，True 表示该位置不可落子
frozen: list[list[bool]]  # frozen[row][col]
```

### 2.2 技能系统

```python
# 枚举技能类型
from enum import Enum
class SkillType(Enum):
    BOMB = 1     # 炸弹：消除选中格及周围8格棋子（需消耗）
    FREEZE = 2   # 冰冻：标记某格，双方不可落子（需消耗）
    UNDO = 3     # 悔棋：撤销上一步落子

# 技能状态
bomb_count: int    # 玩家炸弹剩余次数（初始 1）
freeze_count: int  # 玩家冰冻剩余次数（初始 1）
undo_count: int    # 玩家悔棋剩余次数（初始 1）
active_skill: SkillType | None  # 当前选中的技能
```

### 2.3 游戏状态机

```python
class GameState(Enum):
    PLAYER_TURN = 1   # 玩家回合：正常落子
    SKILL_SELECT = 2  # 技能选择：已点技能按钮，等待点击棋盘
    AI_TURN = 3       # AI 回合
    GAME_OVER = 4     # 游戏结束
```

### 2.4 棋步历史（用于悔棋）

```python
# 列表，每个元素为 (row, col, player, was_frozen_cleared: bool)
# 用于悔棋时恢复棋盘状态
move_history: list[tuple]
```

---

## 三、类拆分设计

### 文件结构

```
五子棋/
├── constants.py    # 常量定义（无类，纯模块）
└── main.py         # 以下类的定义 + 主循环
```

### 3.1 `constants.py` —— 常量模块

| 分类 | 内容 |
|------|------|
| 颜色常量 | `BLACK`, `WHITE`, `BOARD_COLOR`, `LINE_COLOR`, `BTN_COLOR`, `FROZEN_COLOR` 等 |
| 尺寸常量 | `CELL_SIZE=40`, `MARGIN=30`, `BOARD_SIZE=15`, `RADIUS=17` |
| 窗口尺寸 | `WIDTH`, `HEIGHT`（右侧留出 200px 面板区） |
| 玩家枚举 | `EMPTY=0`, `BLACK_PLAYER=1`, `WHITE_PLAYER=2` |

### 3.2 `main.py` —— 核心模块（3 个类 + 主函数）

#### 类 1: `Board` —— 棋盘逻辑层（~80行）

**职责**：纯数据处理，不涉及 pygame 渲染。

| 属性 | 类型 | 说明 |
|------|------|------|
| `size` | int | 15 |
| `grid` | list[list[int]] | 棋盘数据 |
| `frozen` | list[list[bool]] | 冰冻标记 |
| `history` | list[tuple] | 落子历史 |

| 方法 | 说明 |
|------|------|
| `__init__(size=15)` | 初始化空棋盘 |
| `reset()` | 重置所有状态 |
| `is_empty(row, col) -> bool` | 判断是否可落子（空且未冰冻） |
| `place(row, col, player) -> bool` | 落子，记录历史，返回是否成功 |
| `undo() -> tuple | None` | 撤销最后一步，返回被撤销的信息 |
| `check_win(row, col, player) -> bool` | 判定最后落子是否形成五连珠 |
| `freeze_cell(row, col) -> bool` | 冰冻指定格，返回是否成功 |
| `bomb(row, col) -> list[tuple]` | 炸弹消除，返回被清除的棋子列表 |
| `get_valid_moves() -> list[tuple]` | 获取所有可落子位置 |

#### 类 2: `GameRenderer` —— 渲染层（~100行）

**职责**：所有 pygame 绘制逻辑。

| 属性 | 类型 | 说明 |
|------|------|------|
| `screen` | pygame.Surface | 主窗口 |
| `font` | pygame.font.Font | 字体 |

| 方法 | 说明 |
|------|------|
| `__init__(screen)` | 保存 screen 引用，初始化字体 |
| `draw_board()` | 绘制棋盘网格（15×15 线） |
| `draw_piece(row, col, player)` | 绘制单个棋子 |
| `draw_all_pieces(board)` | 遍历棋盘绘制所有棋子 |
| `draw_frozen(board)` | 绘制冰冻标记（半透明蓝色方块） |
| `draw_sidebar(state, skill_counts)` | 绘制右侧面板：回合提示、技能按钮、剩余次数 |
| `draw_win_message(winner)` | 绘制胜利弹窗 |
| `get_cell_from_pos(mouse_x, mouse_y) -> tuple | None` | 鼠标坐标 → 棋盘坐标 |
| `get_skill_from_pos(mouse_x, mouse_y) -> SkillType | None` | 鼠标坐标 → 技能按钮 |

#### 类 3: `AIPlayer` —— AI 对手（~100行）

**职责**：基于贪心打分算法的白棋 AI。

| 方法 | 说明 |
|------|------|
| `__init__(board: Board)` | 持有 Board 引用 |
| `get_best_move() -> tuple` | 对外接口，返回最佳落子位置 |
| `_evaluate_position(row, col, player) -> int` | 评估某位置对某玩家的价值（核心打分） |
| `_count_direction(row, col, dr, dc, player) -> int` | 沿某方向连续子数 |
| `_score_pattern(consecutive, open_ends) -> int` | 根据连子数和开放端打分 |

**打分策略（贪心）**：

```
对每个空位 (r, c)：
  进攻分 = 评估 AI(白) 在此落子的收益
  防守分 = 评估 玩家(黑) 在此落子的收益 × 0.9
  总分 = max(进攻分, 防守分)
  选总分最高的位置
```

得分规则：
- 活四/死四：100000
- 活三：10000
- 死三：1000
- 活二：500
- 死二：100
- 活一：50
- 周围无子：10

---

## 四、分步骤开发路线图

### Step 1：搭建骨架 —— `constants.py` + 窗口框架（~30分钟）

**产出**：
- 完成 `constants.py` 所有常量定义
- 在 `main.py` 创建 pygame 窗口（`WIDTH × HEIGHT`）
- 实现主循环骨架（事件轮询 + 退出处理）
- 运行后出现空白窗口即为成功

**测试**：窗口正常打开、关闭，无报错。

---

### Step 2：棋盘渲染 —— `GameRenderer.draw_board` + `draw_piece`（~30分钟）

**产出**：
- 实现 `GameRenderer` 类
- 绘制 15×15 网格线
- 绘制棋子（黑圆 + 白圆 + 黑边）
- 实现 `get_cell_from_pos` 坐标转换

**测试**：看到完整棋盘，手动在代码中硬编码几个棋子验证绘制效果。

---

### Step 3：棋盘逻辑 —— `Board` 类（~40分钟）

**产出**：
- 实现 `Board` 类的所有属性和方法
- 实现 `check_win`（8方向扫描五连珠）
- 实现落子历史记录

**测试**：在终端写简单测试，验证落子、胜负判定、边界条件。

---

### Step 4：玩家落子交互（~30分钟）

**产出**：
- 主循环中处理鼠标点击事件
- 调用 `get_cell_from_pos` → `board.place()`
- 落子后立即 `check_win`
- 实现回合切换（玩家 → AI）

**测试**：能正常点击落子，交替下黑白棋。

---

### Step 5：AI 玩家 —— `AIPlayer` 类（~50分钟）

**产出**：
- 实现 `AIPlayer` 完整贪心打分算法
- 四方向扫描连子 + 开放端判断
- 主循环中集成 AI 回合（玩家落子后 AI 自动响应）

**测试**：能和人机正常对弈，AI 有一定攻防能力。

---

### Step 6：技能系统（~60分钟）

**产出**：
- 实现 `SkillType` 枚举和技能计数
- 实现 `active_skill` 状态管理
- **炸弹**：选中技能 → 点击棋盘 → 清除 3×3 区域棋子 → 技能数 -1
- **冰冻**：选中技能 → 点击棋盘 → 标记冰冻 → 技能数 -1
- **悔棋**：点击悔棋按钮 → 撤销玩家和 AI 各一步 → 技能数 -1
- 右侧面板绘制技能按钮 + 剩余次数
- 点击技能按钮进入 `SKILL_SELECT` 状态

**测试**：三种技能均可正常使用，次数正确扣减，冰冻格不可落子。

---

### Step 7：游戏结束与重置（~20分钟）

**产出**：
- 胜利时显示提示信息
- 空格键或按钮重新开始
- 游戏结束状态下禁止操作

**测试**：五连珠后正确判定胜负，重置功能正常。

---

### Step 8：打磨与调优（~30分钟）

**产出**：
- UI 美化（配色、字体、圆角）
- AI 打分参数微调
- 边界条件处理（棋盘满、技能耗尽、冰冻区落子等）
- 代码注释整理

**测试**：完整游玩流程，覆盖各种边界情况。

---

## 五、关键设计决策

1. **棋盘坐标系统**：`grid[row][col]`，row=0 为顶部，col=0 为左侧
2. **窗口布局**：左侧 630px 棋盘（15×40+30），右侧 200px 信息面板
3. **技能限制**：技能只能在玩家回合使用，AI 不使用技能
4. **悔棋逻辑**：撤销玩家最后一步 + AI 最后一步（共两步），因为玩家只有在对 AI 走法不满意时才悔棋
5. **炸弹范围**：选中格 + 周围 8 格（3×3 区域），只清除棋子不清除冰冻标记
6. **冰冻视觉**：半透明淡蓝色方块覆盖在格子上

---

## 六、预计总代码量

| 文件 | 预估行数 |
|------|---------|
| `constants.py` | ~30 行 |
| `main.py` | ~450 行 |
| **合计** | **~480 行** |
