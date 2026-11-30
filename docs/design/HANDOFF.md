# 岁影弈 · 界园皮肤交接

设置仍显示四套皮肤。要查看本轮界园界面，在主菜单的「设置」中选择「新皮肤」。游戏以 `.\.venv\Scripts\python.exe -B main.py` 启动，窗口可调整尺寸。计划见 [Artical_Redesign_Plan.md](../../Artical_Redesign_Plan.md)。

| 交付 | 位置 |
| --- | --- |
| 视觉证据与规范 | [第二轮参考审计](JIEYUAN_STUDY.md)、[第一轮参考审计](REFERENCE_AUDIT.md)、[DESIGN.md](../../DESIGN.md) |
| 素材来源、尺寸、透明度、适用状态与哈希 | [ASSET_MANIFEST.json](ASSET_MANIFEST.json) |
| 验收数据、截图与差异 | [VISUAL_QA.md](VISUAL_QA.md) |
| 原始图层与界园绘制 | `assets/skins/jade_lattice/ui/`、`assets/skins/jade_lattice/theme.json`、`event_ui.py` |
| 共用绘制与交互接入 | `themed_renderer.py`、`ui_widgets.py`、`ui_themes.py`、`game_view.py` |
| 窗口与鼠标坐标映射 | `ui_viewport.py`、`app.py` |

`theme.json` 中的 `event_ui` 选择使用界园图层。清单按功能角色集中指定素材，原图复制入包。缺少必要图层时，该主题回退到内置旧皮肤。木色、墨色以及旧皮肤走各自已有的绘制路径。窗口缩放与画面样式均在表现层处理。

可以从 `VISUAL_QA.md` 直接复查主菜单、棋盘、技能、暂停、设置、联机和结算。保留的视觉缺口为缺少界园原生音量滑块和独立按下帧。对应源文件到位时，可在现有控件位置接入并重新截图。
