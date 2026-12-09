"""
技能五子棋 - 常量定义模块
============================
包含游戏中所有用到的颜色、尺寸、枚举常量。
"""

from enum import Enum
import os
import sys

# ============================================================
# 终极单文件打包绝对路径寻址函数
# ============================================================
def get_resource_path(relative_path):
    """
    获取资源的绝对路径，兼容 PyInstaller 单文件打包。
    - 如果是直接在 PyCharm 运行，使用普通的相对路径
    - 如果是被打包成 exe 运行，使用 sys._MEIPASS 临时解压目录
    """
    if hasattr(sys, '_MEIPASS'):
        # PyInstaller 会创建一个临时文件夹，并将路径存放在 sys._MEIPASS 中
        base_path = sys._MEIPASS
    else:
        # 开发环境下，以当前 constants.py 文件所在目录为基准
        base_path = os.path.abspath(os.path.dirname(__file__))

    return os.path.join(base_path, relative_path)

# ============================================================
#
# ============================================================

PORT = 8888
IS_HOST=False

# ============================================================
# 枚举类型
# ============================================================

class SkillType(Enum):
    """技能类型枚举"""
    BOMB = 1     # 炸弹：清除选中格及周围 8 格棋子
    FREEZE = 2   # 冰冻：标记某格，双方不可落子
    UNDO = 3     # 悔棋：撤销上一步落子
    SHIFT = 4    # 移位：随机移动一颗棋子到空地（无差别）
    PUNCH = 5    # 破阵：消除选中格所在整列所有棋子
    PLANT = 6    # 耕耘：在空地种下种子，种子每回合蔓延阻挡落子，有生命周期


class GameState(Enum):
    """游戏状态机枚举"""
    MAIN_MENU = 0      # 主菜单
    PLAYER_TURN = 1    # 玩家回合：正常落子
    SKILL_SELECT = 2   # 技能选择：已点技能按钮，等待点击棋盘
    AI_TURN = 3        # AI 回合
    GAME_OVER = 4      # 游戏结束
    LEVEL_CLEAR = 5    # 关卡通关
    ALL_CLEAR = 6      # 全部通关
    OPPONENT_TURN = 7  # 对手回合

class LevelType(Enum):
    """关卡枚举"""
    LEVEL_1_CHONGYUE = 1  # 第一关 - 重岳
    LEVEL_2_NIAN = 2      # 第二关 - 年
    LEVEL_3_DUSK = 3      # 第三关 - 夕
    LEVEL_4_SHU = 4       # 第四关 - 黍
    LEVEL_5_WANG = 5      # 第五关 - 望
    LEVEL_0_Doctor = 6
    LEVEL_TEST = 7
    LEVEL_6_JIE = 8
    LEVEL_7_YI = 9
    LEVEL_8_JI = 10
    LEVEL_9_JUN = 11
    LEVEL_10_LING = 12
    LEVEL_11_YU = 13

class GameMode(Enum):
    """游戏模式枚举"""
    AI_MODE = 1     # AI模式
    FAST_MODE = 2
    LOCAL_MODE = 3  # 本地对战模式
    NET_MODE = 4    # 网络对战模式

# ============================================================
# 棋盘与窗口尺寸
# ============================================================

BOARD_SIZE = 15          # 棋盘大小：15行 × 15列
CELL_SIZE = 40           # 每个格子的像素大小
MARGIN = 30              # 棋盘边缘与窗口边缘的间距
BOARD_PX = BOARD_SIZE * CELL_SIZE  # 棋盘总像素宽度 (15 × 40 = 600)

# 窗口尺寸：棋盘区 + 右侧信息面板区
PANEL_WIDTH = 200        # 右侧面板宽度
WIDTH = BOARD_PX + MARGIN * 2 + PANEL_WIDTH  # 窗口总宽度：600 + 60 + 200 = 860
HEIGHT = BOARD_PX + MARGIN * 2                # 窗口总高度：600 + 60 = 660

# UI 字体：按系统可用字体依次回退，优先使用清晰的中文无衬线字体。
UI_FONT_FAMILY = "Microsoft YaHei UI,Microsoft YaHei,SimHei,Arial"
UI_FONT_SIZE_SMALL = 15
UI_FONT_SIZE_BODY = 18
UI_FONT_SIZE_TITLE = 24
UI_FONT_SIZE_DISPLAY = 32
UI_TEXT_LINE_GAP = 6

# 默认播放增益（0.0 到 1.0）；独立配置以便统一调整。
MUSIC_VOLUME = 0.10
SOUND_EFFECT_VOLUME = 0.20
BOSS_VOICE_VOLUME = 0.13
MAX_MUSIC_VOLUME = 0.35
MAX_SOUND_EFFECT_VOLUME = 0.35
VOLUME_STEP = 0.05
BOARD_SKINS = ("原画", "木色", "墨色")

# ============================================================
# 颜色常量 (RGB)
# ============================================================

# 棋盘与背景
BG_COLOR = (238, 207, 161)       # 棋盘背景色（木色）
LINE_COLOR = (0, 0, 0)           # 棋盘网格线颜色（黑色）
PANEL_COLOR = (50, 50, 50)       # 侧边面板背景色（深灰）

# 棋子颜色
BLACK_STONE = (0, 0, 0)          # 黑子颜色
WHITE_STONE = (240, 240, 240)    # 白子颜色
STONE_BORDER = (100, 100, 100)   # 棋子边框颜色（灰边，让白子可见）

# UI 文字与按钮颜色
TEXT_COLOR = (255, 255, 255)     # 面板文字颜色（白色）
TEXT_DARK = (30, 30, 30)         # 深色文字（用于弹窗）
BTN_COLOR = (40, 40, 45)         # 按钮颜色（深灰底色）
BTN_HOVER = (60, 60, 68)         # 按钮悬停颜色
BTN_DISABLED = (60, 60, 60)      # 按钮禁用颜色（灰色）
BTN_ACTIVE = (180, 150, 50)      # 按钮选中颜色（暗金色）
BTN_ACTIVE_BLUE = (60, 120, 200) # 按钮选中颜色（亮蓝色）
BTN_BORDER = (100, 100, 110)     # 按钮描边（浅灰）
BTN_BORDER_ACTIVE = (220, 200, 80) # 按钮选中描边（金色）
WIN_BG = (255, 215, 0)           # 胜利弹窗背景色（金色）
OVERLAY_COLOR = (0, 0, 0, 128)   # 胜利弹窗遮罩（半透明黑）
GLASS_ALPHA = (0, 0, 0, 150)     # 玻璃态侧边栏半透明底色

# 特殊效果颜色
FROZEN_COLOR = (80, 140, 255, 200)     # 冰冻标记颜色（半透明蓝，更明显）
HIGHLIGHT_COLOR = (255, 100, 100)      # 选中高亮颜色（红色）
WIN_LINE_COLOR = (255, 50, 50)         # 获胜连线颜色（醒目红色）
WIN_LINE_WIDTH = 4                     # 获胜连线宽度
WIN_HIGHLIGHT_COLOR = (255, 200, 50)   # 获胜棋子光晕颜色（金色）

# 快棋模式倒计时颜色
TIMER_BAR_BG = (40, 40, 45)           # 倒计时条背景
TIMER_BAR_FILL = (80, 200, 120)       # 倒计时条填充（绿→黄→红）
TIMER_BAR_WARN = (240, 200, 40)       # 倒计时警告色（黄）
TIMER_BAR_DANGER = (220, 50, 50)      # 倒计时危险色（红）
TIMER_BAR_WIDTH = 180                 # 倒计时条宽度
TIMER_BAR_HEIGHT = 16                 # 倒计时条高度
BLITZ_TIME_LIMIT = 5000               # 快棋模式时限（毫秒）

# 占位图纯色（当图片加载失败时使用）
PLACEHOLDER_BG_COLORS = {
    LevelType.LEVEL_1_CHONGYUE: (40, 30, 20),  # 暗金褐 — 重岳
    LevelType.LEVEL_2_NIAN: (40, 20, 20),      # 深红褐 — 年
    LevelType.LEVEL_3_DUSK: (20, 20, 50),      # 深蓝紫 — 夕
    LevelType.LEVEL_4_SHU: (60, 50, 20),       # 土黄褐 — 黍
    LevelType.LEVEL_5_WANG: (20, 40, 20),      # 深绿 — 望
}
PLACEHOLDER_BOSS_COLORS = {
    LevelType.LEVEL_1_CHONGYUE: (180, 140, 40),  # 暗金 — 重岳
    LevelType.LEVEL_2_NIAN: (180, 60, 60),       # 红 — 年
    LevelType.LEVEL_3_DUSK: (80, 80, 180),       # 蓝紫 — 夕
    LevelType.LEVEL_4_SHU: (180, 160, 60),       # 土金 — 黍
    LevelType.LEVEL_5_WANG: (60, 160, 80),       # 绿 — 望
}

# ============================================================
# 棋子大小
# ============================================================

PIECE_RADIUS = CELL_SIZE // 2 - 2   # 棋子半径（18px），比格子略小留缝隙

# ============================================================
# 玩家 / 棋子枚举
# ============================================================

EMPTY = 0            # 空位
BLACK_PLAYER = 1     # 黑子（玩家/AI模式 玩家1/pvp模式）
WHITE_PLAYER = 2     # 白子（AI/AI模式 玩家2/pvp模式）
SEED = 3             # 种子（黍的耕耘/玩家播种）

# ============================================================
# 当前回合所属布尔值
# ============================================================

IS_MY_TURN =True

# ============================================================
# 当前棋子所属布尔值
# ============================================================

IS_BLACK =True

# ============================================================
# 技能初始次数
# ============================================================

INIT_BOMB_COUNT = 1   # 炸弹初始次数
INIT_FREEZE_COUNT = 1 # 冰冻初始次数
INIT_UNDO_COUNT = 1   # 悔棋初始次数

# ============================================================
# 资源路径常量 (使用绝对寻址函数)
# ============================================================

# 资源根目录
ASSET_DIR = get_resource_path("assets")
SOUND_DIR = os.path.join(ASSET_DIR, "sounds")

# 图片路径预设
IMAGE_PATHS = {
    "bg_fight": os.path.join(ASSET_DIR, "bg_fight.png"),
    "bg_level1": os.path.join(ASSET_DIR, "bg_chongyue.png"),
    "bg_level2": os.path.join(ASSET_DIR, "bg_nian.png"),
    "bg_level3": os.path.join(ASSET_DIR, "bg_dusk.png"),
    "bg_level4": os.path.join(ASSET_DIR, "bg_shu.png"),
    "bg_level5": os.path.join(ASSET_DIR, "bg_wang.png"),
    "boss_chongyue": os.path.join(ASSET_DIR, "chongyue.png"),
    "boss_nian": os.path.join(ASSET_DIR, "nian.png"),
    "boss_dusk": os.path.join(ASSET_DIR, "dusk.png"),
    "boss_shu": os.path.join(ASSET_DIR, "shu.png"),
    "boss_wang": os.path.join(ASSET_DIR, "wang.png"),
}

# 音效路径预设
SOUND_PATHS = {
    "place": os.path.join(SOUND_DIR, "place.wav"),
    "bomb": os.path.join(SOUND_DIR, "bomb.wav"),
    "freeze": os.path.join(SOUND_DIR, "freeze.wav"),
    "undo": os.path.join(SOUND_DIR, "undo.wav"),
    "win": os.path.join(SOUND_DIR, "win.wav"),
    "lose": os.path.join(SOUND_DIR, "lose.wav"),
    "level_clear": os.path.join(SOUND_DIR, "level_clear.wav"),
    "bgm": os.path.join(SOUND_DIR, "bgm.mp3"),
    "capture": os.path.join(SOUND_DIR, "capture.wav"),
    "punch": os.path.join(SOUND_DIR, "punch.wav"),
    "plant": os.path.join(SOUND_DIR, "plant.wav"),
    # Boss 专属胜负台词语音
    "win_chongyue": os.path.join(SOUND_DIR, "win_chongyue.wav"),
    "lose_chongyue": os.path.join(SOUND_DIR, "lose_chongyue.wav"),
    "win_nian": os.path.join(SOUND_DIR, "win_nian.wav"),
    "lose_nian": os.path.join(SOUND_DIR, "lose_nian.wav"),
    "win_dusk": os.path.join(SOUND_DIR, "win_dusk.wav"),
    "lose_dusk": os.path.join(SOUND_DIR, "lose_dusk.wav"),
    "win_shu": os.path.join(SOUND_DIR, "win_shu.wav"),
    "lose_shu": os.path.join(SOUND_DIR, "lose_shu.wav"),
    "win_wang": os.path.join(SOUND_DIR, "win_wang.wav"),
    "lose_wang": os.path.join(SOUND_DIR, "lose_wang.wav"),
}

# ============================================================
# Boss 台词与诗号映射
# ============================================================

# 技能提示文本
SKILL_TIPS = {
    LevelType.LEVEL_1_CHONGYUE: "技能：每5回合震碎随机行列",
    LevelType.LEVEL_2_NIAN: "技能：每6回合随机天灾轰炸",
    LevelType.LEVEL_3_DUSK: "技能：每4回合落下墨汁冰冻",
    LevelType.LEVEL_4_SHU: "技能：耕耘播种并随回合不断蔓延",
    LevelType.LEVEL_5_WANG: "技能：每5回合无差别抹除3子",
}

# Boss 诗号（四言，每行两句，共四句）
BOSS_POEMS = {
    LevelType.LEVEL_1_CHONGYUE: ["烽动鼓鸣 千军即发", "武极弭乱 亦能致乱"],
    LevelType.LEVEL_2_NIAN: ["凡物之变 日夜不息", "泡影无踪 唯付一笑"],
    LevelType.LEVEL_3_DUSK: ["良辰美景 自有去时", "未若画中 墨香长留"],
    LevelType.LEVEL_4_SHU: ["枯田万亩 静守千年", "壤成膏沃 百谷丰登"],
    LevelType.LEVEL_5_WANG: ["棋逢对手 相与有成", "弈枰胜负 谋定看天"],
}

# Boss 结算台词：玩家赢时的台词
BOSS_WIN_LINES = {
    LevelType.LEVEL_1_CHONGYUE: "从容落子，布局谋胜.......博士，没想到你竟然也是个难得的棋手啊。",
    LevelType.LEVEL_2_NIAN: "不错嘛！在你身上，我看到了你们的一线希望哦。",
    LevelType.LEVEL_3_DUSK: "丹青和干戈，本来是离得很远的。但劲力到了，战争也是艺术",
    LevelType.LEVEL_4_SHU: "谷种入田野，又是一个好时节",
    LevelType.LEVEL_5_WANG: "有些手段.......再来一局如何？！",
}

# Boss 结算台词：玩家输时的台词
BOSS_LOSE_LINES = {
    LevelType.LEVEL_1_CHONGYUE: "形不成形，意不在意，再回去练练吧。",
    LevelType.LEVEL_2_NIAN: "我为什么要在你们这些低劣造物上浪费时间？",
    LevelType.LEVEL_3_DUSK: "嗯.......没画好的画就该撕掉。会让自己丢脸的",
    LevelType.LEVEL_4_SHU: "把你种进地里，你重新长吧。",
    LevelType.LEVEL_5_WANG: "就此罢手，场面还不算难看。",
}

# Boss 语音键映射（玩家赢）
BOSS_WIN_SOUNDS = {
    LevelType.LEVEL_1_CHONGYUE: "win_chongyue",
    LevelType.LEVEL_2_NIAN: "win_nian",
    LevelType.LEVEL_3_DUSK: "win_dusk",
    LevelType.LEVEL_4_SHU: "win_shu",
    LevelType.LEVEL_5_WANG: "win_wang",
}

# Boss 语音键映射（玩家输）
BOSS_LOSE_SOUNDS = {
    LevelType.LEVEL_1_CHONGYUE: "lose_chongyue",
    LevelType.LEVEL_2_NIAN: "lose_nian",
    LevelType.LEVEL_3_DUSK: "lose_dusk",
    LevelType.LEVEL_4_SHU: "lose_shu",
    LevelType.LEVEL_5_WANG: "lose_wang",
}
