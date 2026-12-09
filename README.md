# 明日方舟主题技能五子棋

一款以《明日方舟》视觉与世界观元素为主题、在传统五子棋基础上加入角色技能与特殊棋盘机制的策略游戏。项目使用 Python 与 Pygame 开发，支持本地对局、AI 对手与联机玩法。

## 主要特色

- 在五子棋规则中加入技能系统与特殊棋盘效果
- 支持人机对战与双人联机
- 提供多套主题界面、棋子皮肤和音效资源
- 包含 AI 决策、网络同步、棋盘状态与主题渲染等模块
- 使用中文界面，针对桌面端窗口进行自适应布局

## 环境要求

- Python 3.10 或更高版本
- Pygame

## 安装与运行

```bash
python -m pip install pygame
python main.py
```

也可以在项目虚拟环境中安装依赖后运行：

```powershell
.\.venv\Scripts\Activate.ps1
python -m pip install pygame
python main.py
```

## 项目结构

```text
.
├── main.py              # 游戏启动入口
├── app.py               # 应用状态与主循环
├── ai.py                # AI 对手
├── board.py             # 棋盘与技能规则
├── network.py           # 联机通信
├── game_view.py         # 对局界面
├── themed_renderer.py   # 主题渲染
├── ui_themes.py         # 界面主题
├── assets/              # 图片、皮肤、字体与音效
└── docs/                # 设计与开发文档
```

## 开发说明

项目使用模块化结构组织棋盘逻辑、AI、网络通信和界面渲染。新增主题或角色技能时，建议分别扩展 `ui_themes.py`、`themed_renderer.py` 与棋盘规则模块，并通过联机状态同步逻辑保持一致。

## 许可证

本项目仅用于学习与交流。《明日方舟》及相关素材、角色与商标归其各自权利人所有。
