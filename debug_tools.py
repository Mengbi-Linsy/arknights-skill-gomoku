"""Session-only game test access and stage selection."""

from constants import LevelType

DEBUG_ACCESS_CODE = "325799"

DEBUG_LEVELS = (
    (LevelType.LEVEL_1_CHONGYUE, "第一关 · 重岳"),
    (LevelType.LEVEL_2_NIAN, "第二关 · 年"),
    (LevelType.LEVEL_3_DUSK, "第三关 · 夕"),
    (LevelType.LEVEL_4_SHU, "第四关 · 黍"),
    (LevelType.LEVEL_5_WANG, "第五关 · 望"),
    (LevelType.LEVEL_0_Doctor, "隐藏关 · 博士"),
    (LevelType.LEVEL_TEST, "通用测试关"),
    (LevelType.LEVEL_6_JIE, "测试关 · 颉"),
    (LevelType.LEVEL_7_YI, "测试关 · 易"),
    (LevelType.LEVEL_8_JI, "测试关 · 绩"),
    (LevelType.LEVEL_9_JUN, "测试关 · 均"),
    (LevelType.LEVEL_10_LING, "测试关 · 令"),
    (LevelType.LEVEL_11_YU, "测试关 · 余"),
)

DEBUG_STAGE_LEVELS = frozenset(level for level, _ in DEBUG_LEVELS[5:])
DEBUG_CHARACTER_LEVELS = frozenset(
    level for level, _ in DEBUG_LEVELS if level.value >= LevelType.LEVEL_6_JIE.value
)
DEBUG_TEST_SEQUENCE = (
    LevelType.LEVEL_TEST,
    LevelType.LEVEL_0_Doctor,
    LevelType.LEVEL_6_JIE,
    LevelType.LEVEL_7_YI,
    LevelType.LEVEL_8_JI,
    LevelType.LEVEL_9_JUN,
    LevelType.LEVEL_10_LING,
    LevelType.LEVEL_11_YU,
)
