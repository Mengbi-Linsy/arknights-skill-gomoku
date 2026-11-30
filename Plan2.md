# 《岁影弈》 V2.0 - 升级开发计划

---

## 一、项目概览

在已跑通的《技能五子棋》基础上进行**增量迭代**，将其改造为包含 **3 个关卡** 的明日方舟主题闯关 Demo。维持 `constants.py` + `main.py` 两文件架构不变，对现有类进行方法新增和主循环改造。

| 文件 | V1.0 职责 | V2.0 增量 |
|------|----------|----------|
| `constants.py` | 颜色/尺寸/枚举 | 关卡枚举、图片/音频路径常量 |
| `main.py` | Board + GameRenderer + AIPlayer + 主循环 | 图片渲染、围棋提子、关卡切换、天灾系统、音效 |

---

## 二、新增数据结构设计

### 2.1 关卡枚举

```python
class LevelType(Enum):
    LEVEL_1_NIAN = 1      # 年关：环境=每6回合炸弹，玩家无技能
    LEVEL_2_DUSK = 2      # 夕关：环境=每4回合冰冻，玩家有炸弹
    LEVEL_3_CHONGYUE = 3  # 重岳关：AI可提子，玩家有炸弹+冰冻+悔棋
```

### 2.2 关卡状态机

```python
class LevelState(Enum):
    PLAYING = 1           # 正常对局中
    LEVEL_CLEAR = 2       # 玩家获胜，显示"获得权能"弹窗，等待按空格
    ALL_CLEAR = 3         # 三关全通，显示通关画面
```

### 2.3 关卡配置表 (dict)

```python
LEVEL_CONFIG = {
    LevelType.LEVEL_1_NIAN: {
        "name": "年",
        "boss_image": "assets/nian.png",
        "bg_image": "assets/bg_nian.png",
        "player_skills": {},                          # 玩家初始无技能
        "unlock_skill": SkillType.BOMB,               # 过关解锁炸弹
        "env_disaster": "bomb",                        # 天灾类型
        "disaster_interval": 6,                        # 每6回合触发
        "ai_privilege": None,                          # AI无特权
    },
    LevelType.LEVEL_2_DUSK: {
        "name": "夕",
        "boss_image": "assets/dusk.png",
        "bg_image": "assets/bg_dusk.png",
        "player_skills": {SkillType.BOMB: 1},          # 继承上关：炸弹×1
        "unlock_skill": SkillType.FREEZE,              # 过关解锁冰冻
        "env_disaster": "freeze",                       # 天灾类型
        "disaster_interval": 4,                         # 每4回合触发
        "ai_privilege": None,
    },
    LevelType.LEVEL_3_CHONGYUE: {
        "name": "重岳",
        "boss_image": "assets/chongyue.png",
        "bg_image": "assets/bg_chongyue.png",
        "player_skills": {SkillType.BOMB: 1, SkillType.FREEZE: 1},  # 继承前两关
        "unlock_skill": None,                          # 最后一关，无解锁
        "env_disaster": None,                          # 无天灾
        "disaster_interval": 0,
        "ai_privilege": "capture",                     # AI特权：围棋提子
    },
}
```

### 2.4 新增主循环状态变量

```python
current_level: LevelType       # 当前关卡 (默认 LEVEL_1_NIAN)
level_state: LevelState        # 关卡内状态 (PLAYING / LEVEL_CLEAR / ALL_CLEAR)
total_turns: int               # 本关累计回合数（每次AI落子后+1，用于天灾计时）
unlocked_skills: dict          # 已解锁并继承到下一关的技能 {SkillType: count}
```

### 2.5 资源加载结构

```python
# GameRenderer 中新增
self.images: dict[str, pygame.Surface]   # {"bg_level1": Surface, "boss_nian": Surface, ...}
self.sounds: dict[str, pygame.mixer.Sound]  # {"place": Sound, "bomb": Sound, "win": Sound, ...}
```

### 2.6 围棋提子数据结构 (Board 新增)

```python
# Board 新增属性
self.group_cache: dict          # 连通块缓存（可选优化）

# 新增方法
capture_dead_pieces(opponent: int) -> list[tuple]
    # 扫描棋盘上所有 opponent 的棋子连通块
    # 若某块"气"=0（完全无相邻空位），则提走整块
    # 返回被提走的棋子坐标列表
```

---

## 三、类拆分增量设计

### 3.1 `constants.py` 增量

| 新增内容 | 类型 | 说明 |
|---------|------|------|
| `LevelType` 枚举 | Enum | 3个关卡 |
| `LevelState` 枚举 | Enum | 关卡内状态 |
| `ASSET_DIR` | str | 资源根目录 `"assets/"` |
| `IMAGE_PATHS` | dict | 图片路径预设 `{"bg_lv1": "bg_nian.png", ...}` |
| `SOUND_PATHS` | dict | 音频路径预设 `{"place": "place.wav", ...}` |
| `DISASTER_BOMB_RADIUS` | int | 天灾炸弹范围 (默认1，即3×3) |
| `DISASTER_FREEZE_COUNT` | int | 天灾冰冻格数 (默认1) |

### 3.2 `Board` 类增量

| 新增方法 | 说明 | 复杂度 |
|---------|------|--------|
| `capture_dead_pieces(opponent: int) -> list[tuple]` | 围棋算气提子：BFS/DFS 找出 opponent 所有连通块，气为0的提走 | 中 |
| `_get_group_and_liberties(row, col, player) -> tuple[set, int]` | 私有辅助：从(row,col)出发BFS，返回该连通块坐标集合和气的数量 | 中 |

**围棋提子算法详述**：

```
capture_dead_pieces(opponent):
    1. 遍历棋盘所有位置
    2. 对每个 opponent 的棋子，若未访问过：
       a. BFS 收集该棋子所在连通块的全部坐标
       b. 同时统计该连通块的"气"（相邻 EMPTY 格数量，去重）
       c. 若 气 == 0：
          - 将该连通块所有棋子从 grid 中清除 (设为 EMPTY)
          - 从 history 中移除对应记录
          - 加入返回列表
    3. 返回所有被提走的棋子坐标列表
```

**BFS 算气细节**：
- 连通定义：上下左右四方向相邻的同色棋子
- 气定义：连通块中任意棋子上下左右四方向相邻的 EMPTY 格（集合去重）
- 被冰冻的 EMPTY 格**不算气**（因为双方都无法落子）

### 3.3 `GameRenderer` 类增量

| 新增/修改方法 | 说明 |
|-------------|------|
| `__init__` 修改 | 新增 `load_images()` 和 `load_sounds()` 调用 |
| `load_images() -> None` | 加载所有图片资源，`try...except` 防崩，失败则记录缺失标记 |
| `load_sounds() -> None` | 加载所有音频资源，`try...except` 防崩 |
| `play_sound(name: str) -> None` | 安全播放音效，找不到文件则静默忽略 |
| `draw_board()` 修改 | 底层铺设 `bg_image`，棋盘线改为半透明叠加 |
| `draw_boss_portrait(level: LevelType) -> None` | 在侧边栏上方绘制 Boss 立绘（若加载失败画占位矩形） |
| `draw_sidebar()` 修改 | 增加关卡名、回合计数显示；根据 `player_skills` 动态显示按钮 |
| `draw_level_clear_overlay(level: LevelType, unlock_skill: SkillType | None) -> None` | 过关弹窗："获得权能" + 解锁技能提示 |
| `draw_all_clear_overlay() -> None` | 三关全通弹窗 |

### 3.4 `AIPlayer` 类增量

| 新增/修改 | 说明 |
|----------|------|
| `__init__` 修改 | 新增 `level` 参数，根据关卡调整策略 |
| `get_best_move()` 修改 | 第三关 AI 落子时优先考虑能吃子的位置（额外加分） |
| `_evaluate_capture(row, col) -> int` | 评估某位置落子后能提掉多少黑子，转化为额外分数 |

### 3.5 主循环增量

| 新增模块/逻辑 | 说明 |
|-------------|------|
| 关卡初始化函数 `init_level(level)` | 根据 `LEVEL_CONFIG` 设置棋盘、技能、天灾参数 |
| 天灾系统 `trigger_disaster()` | AI落子后检查 `total_turns % interval == 0`，执行炸弹/冰冻 |
| 过关流程 | PLAYING → 玩家获胜 → LEVEL_CLEAR 弹窗 → 空格键 → `current_level++` → 继承技能 → 重置棋盘 |
| 全通流程 | 第三关获胜 → ALL_CLEAR 弹窗 → 空格键回到标题 |
| 音效触发点 | 落子时、炸弹时、冰冻时、获胜时、过关时 |

---

## 四、分步骤开发路线图

### Step 1：视觉与音频底座升级（~40分钟）

**目标**：搭好图片渲染和音效播放的架子，即使没有真实素材也能降级运行。

**产出**：
- `constants.py`：新增 `LevelType`、`LevelState` 枚举，图片/音频路径常量字典
- `GameRenderer.__init__` 改造：
  - `load_images()`：用 `try...except` 加载所有关卡背景图和 Boss 立绘，失败则用纯色 Surface 占位
  - `load_sounds()`：加载落子、炸弹、冰冻、胜利音效
  - `play_sound(name)`：安全播放方法
- `draw_board()` 改造：底层铺设背景图（`self.screen.blit(bg_image, (0,0))`），再画棋盘线
- `draw_boss_portrait(level)`：侧边栏上方根据关卡绘制 Boss 立绘（160×200 左右）
- `draw_sidebar()` 改造：新增关卡名称显示、总回合数显示

**验证**：运行后看到背景图（或无图时的纯色背景）、Boss 立绘占位、关卡名。

---

### Step 2：引入关卡切换机制与第一关环境系统（~50分钟）

**目标**：实现 3 关框架、第一关可玩、天灾炸弹系统跑通。

**产出**：
- `constants.py`：`LEVEL_CONFIG` 关卡配置字典
- 主循环改造：
  - 新增 `current_level`、`level_state`、`total_turns` 状态变量
  - `init_level(level)` 函数：读取配置 → 设置技能初始值 → 重置棋盘
  - **第一关天灾**：AI 落子后 `total_turns += 1`，若 `total_turns % 6 == 0` → 随机选一个棋盘空位执行 `board.bomb()`
  - 玩家获胜后不直接 GAME_OVER，进入 `LEVEL_CLEAR` 状态
- `GameRenderer.draw_level_clear_overlay()`：过关弹窗显示"击败 年！获得权能：炸弹💣"，提示按空格继续
- 空格键在 `LEVEL_CLEAR` 状态下 → `current_level++` → 继承解锁技能 → 重置棋盘
- 第三关通过后进入 `ALL_CLEAR` 状态

**验证**：第一关完整游玩：玩家 vs AI 对战 → 每6回合自动天灾炸弹 → 玩家获胜 → 弹窗 → 空格进入第二关。

---

### Step 3：引入第二关环境与过关技能解锁继承（~40分钟）

**目标**：第二关可玩，天灾冰冻系统跑通，技能跨关继承验证。

**产出**：
- 第二关天灾：`total_turns % 4 == 0` → 随机选一个未冰冻空位执行 `board.freeze_cell()`
- 技能继承机制：第二关开始时玩家拥有炸弹×1（从第一关继承），过关后解锁冰冻×1
- `draw_sidebar()` 改造：技能按钮根据 `player_skills` 动态显示/隐藏（第一关无技能按钮，第二关有炸弹按钮）
- `draw_level_clear_overlay()`：击败夕后显示"获得权能：冰冻❄"
- 天灾随机逻辑封装为 `trigger_disaster(level, board)` 函数，统一处理

**验证**：第二关完整游玩：炸弹可用 → 每4回合冰冻天灾 → 过关继承冰冻 → 进入第三关时炸弹+冰冻均可用。

---

### Step 4：引入第三关围棋提子算法（~60分钟）

**目标**：实现围棋算气提子、AI 吃子加分、三关全通流程。

**产出**：
- `Board.capture_dead_pieces(opponent)`：BFS 算气提子
- `Board._get_group_and_liberties(row, col, player)`：私有辅助方法
- `AIPlayer` 改造：
  - `_evaluate_capture(row, col)`：模拟落子→调用 `capture_dead_pieces`→返回被提子数×5000 的额外分数
  - `get_best_move()`：在第三关时将提子加分纳入总分计算
- 主循环：第三关 AI 落子后自动调用 `board.capture_dead_pieces(BLACK_PLAYER)` 提走无气黑子
- 第三关无天灾，AI 有提子特权
- 全通弹窗 `draw_all_clear_overlay()`

**验证**：第三关完整游玩：AI 能提吃黑子 → 玩家用炸弹+冰冻+悔棋应对 → 获胜 → 全通弹窗。

---

## 五、音效触发点设计

| 事件 | 音效名 | 触发位置 |
|------|-------|---------|
| 玩家落子 | `place.wav` | `board.place()` 成功后 |
| AI 落子 | `place.wav` | AI 落子后 |
| 炸弹引爆 | `bomb.wav` | `board.bomb()` 调用后 |
| 冰冻生效 | `freeze.wav` | `board.freeze_cell()` 成功后 |
| 天灾触发 | `disaster.wav` | `trigger_disaster()` 执行时 |
| 玩家获胜 | `win.wav` | 五连珠判定后 |
| AI 获胜 | `lose.wav` | AI 五连珠判定后 |
| 过关 | `level_clear.wav` | 过关弹窗显示时 |
| 全通 | `all_clear.wav` | 全通弹窗显示时 |
| 围棋提子 | `capture.wav` | `capture_dead_pieces()` 提子时 |

---

## 六、天灾系统详细设计

### 6.1 天灾炸弹（第一关 - 年）

```
触发条件：total_turns > 0 且 total_turns % 6 == 0
执行逻辑：
  1. 从棋盘上所有 EMPTY 位置中随机选一个作为爆炸中心
  2. 调用 board.bomb(center_row, center_col)
  3. 播放 bomb.wav
  4. 控制台输出："🔥 年的天灾！({r},{c}) 周围被炸毁"
  5. 天灾炸弹不清除冰冻标记（与玩家炸弹行为一致）
```

### 6.2 天灾冰冻（第二关 - 夕）

```
触发条件：total_turns > 0 且 total_turns % 4 == 0
执行逻辑：
  1. 收集所有可冰冻的空位（EMPTY 且未冰冻）
  2. 随机选 1 个
  3. 调用 board.freeze_cell(row, col)
  4. 播放 freeze.wav
  5. 控制台输出："❄ 夕的天灾！({r},{c}) 被冰冻"
```

### 6.3 无天灾（第三关 - 重岳）

第三关无环境天灾，AI 的围棋提子特权替代了天灾的难度。

---

## 七、关卡切换与状态流转图

```
                    ┌──────────┐
                    │ 启动游戏  │
                    └────┬─────┘
                         ▼
              ┌─────────────────────┐
              │   init_level(LV1)   │ ← 棋盘重置、技能=空、turns=0
              └──────────┬──────────┘
                         ▼
              ┌─────────────────────┐
         ┌───▶│   PLAYING (LV1-3)   │
         │    │ 玩家⇄AI + 天灾      │
         │    └──────────┬──────────┘
         │               │
         │     ┌─────────┴──────────┐
         │     ▼                    ▼
         │  AI获胜              玩家获胜
         │  GAME_OVER           │
         │  可重新开始      ┌────┴────┐
         │                  │ LV < 3  │ LV == 3
         │                  ▼         ▼
         │           LEVEL_CLEAR   ALL_CLEAR
         │           弹窗+空格      弹窗+空格
         │               │         (回标题)
         │        current_level++
         │        继承技能+重置
         └───────────────┘
```

---

## 八、关键设计决策

1. **图片降级策略**：所有 `pygame.image.load()` 包裹 `try...except`，失败时用 `pygame.Surface.fill()` 创建纯色占位方块，确保没有图片文件也能运行。

2. **音效降级策略**：`play_sound()` 内部捕获所有异常，找不到文件就静默跳过，不影响游戏逻辑。

3. **技能继承方式**：过关时 `unlocked_skills[unlock_skill] = unlocked_skills.get(unlock_skill, 0) + 1`，进入下一关时 `init_level()` 从 `unlocked_skills` 读取初始技能次数。

4. **天灾不影响胜负判定**：天灾炸弹可能意外清除 AI 的棋子，这是设计意图（增加变数）；天灾不会直接导致五连珠（炸弹清除而非落子）。

5. **围棋提子只针对黑子**：AI 落子后检查黑方（玩家）是否有无气连通块，不检查白方（AI 不会自杀，也不需要）。

6. **天灾回合计数**：`total_turns` 在每次 AI 落子后 +1（即每个完整回合 AI+玩家 算 1 turn），这样天灾间隔"每N回合"与玩家体验对齐。

7. **AI 难度递进**：第一关 AI 不变；第二关 AI 不变但天灾更频繁（4回合）；第三关 AI 获得提子加分能力 + 提子特权。

8. **玩家失败处理**：AI 获胜后进入 GAME_OVER，点击/空格重新开始**当前关卡**（不降级），保留已解锁技能。

---

## 九、文件改动量预估

| 文件 | V1.0 行数 | V2.0 预估行数 | 增量 |
|------|----------|-------------|------|
| `constants.py` | ~90 | ~160 | +70 |
| `main.py` | ~1145 | ~1650 | +505 |
| **合计** | **~1235** | **~1810** | **+575** |

---

## 十、资源文件清单（需用户准备）

```
五子棋/
├── assets/
│   ├── bg_nian.png          # 第一关背景 (860×660)
│   ├── bg_dusk.png          # 第二关背景
│   ├── bg_chongyue.png      # 第三关背景
│   ├── nian.png             # 年 Boss 立绘 (~160×200)
│   ├── dusk.png             # 夕 Boss 立绘
│   ├── chongyue.png         # 重岳 Boss 立绘
│   └── sounds/
│       ├── place.wav        # 落子音效
│       ├── bomb.wav         # 爆炸音效
│       ├── freeze.wav       # 冰冻音效
│       ├── win.wav          # 获胜音效
│       ├── lose.wav         # 失败音效
│       ├── level_clear.wav  # 过关音效
│       ├── all_clear.wav    # 全通音效
│       ├── disaster.wav     # 天灾音效
│       └── capture.wav      # 提子音效
```

> 注：图片和音效为可选资源。代码采用降级策略，缺失资源时用纯色方块和静默跳过替代，不影响游戏逻辑运行。
