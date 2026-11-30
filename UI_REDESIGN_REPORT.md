# 《岁影弈》界面改版与验收

本页截图记录第一轮皮肤。界园当前版本见 [第二轮验收](docs/design/VISUAL_QA.md)。

2026 年 11 月 30 日 · Windows 1280 × 720

在仓库根目录运行 `.\.venv\Scripts\python.exe -B main.py`。主菜单的「设置」可调主音量、音效音量、对局特效和皮肤。皮肤即时预览，点「应用」保存四项，点「取消」「×」或按 Esc 恢复编辑前的皮肤。对局特效开关为预留项。暂停菜单共用音效设置，可即时换肤，回主菜单点「应用」可保存该皮肤。配置位于 `%LOCALAPPDATA%\SuiGomoku\settings.json`。

## 画面对照

| 皮肤 | 主菜单 | 对局 | 设置 | 本地双人结算 |
| --- | --- | --- | --- | --- |
| 新皮肤 | [主菜单](artifacts/ui-redesign/jade_lattice_menu.png) | [对局](artifacts/ui-redesign/jade_lattice_match.png) | [设置](artifacts/ui-redesign/jade_lattice_settings.png) | [结算](artifacts/ui-redesign/jade_lattice_result.png) |
| 旧皮肤 | [主菜单](artifacts/ui-redesign/original_menu.png) | [对局](artifacts/ui-redesign/original_match.png) | [设置](artifacts/ui-redesign/original_settings.png) | [结算](artifacts/ui-redesign/original_result.png) |
| 木色 | [主菜单](artifacts/ui-redesign/wood_menu.png) | [对局](artifacts/ui-redesign/wood_match.png) | [设置](artifacts/ui-redesign/wood_settings.png) | [结算](artifacts/ui-redesign/wood_result.png) |
| 墨色 | [主菜单](artifacts/ui-redesign/ink_menu.png) | [对局](artifacts/ui-redesign/ink_match.png) | [设置](artifacts/ui-redesign/ink_settings.png) | [结算](artifacts/ui-redesign/ink_result.png) |

新皮肤的其他状态见[快棋暂停](artifacts/ui-redesign/jade_lattice_pause.png)、[技能预览](artifacts/ui-redesign/jade_lattice_skill.png)、[环境公告](artifacts/ui-redesign/jade_lattice_announcement.png)、[联机地址](artifacts/ui-redesign/jade_lattice_network.png)、[关卡通关](artifacts/ui-redesign/jade_lattice_level_clear.png)和[最终通关](artifacts/ui-redesign/jade_lattice_all_clear.png)。截图来自 Pygame 渲染画布。

## 逐项验收

游戏使用 Windows 窗口驱动运行。测试向实际 Pygame 事件队列输入操作，并在独立进程验证重启。音频使用 SDL 虚拟音频，读回混音器增益。测试配置写在临时目录。

| 标准 | 结果 |
| --- | --- |
| 1. 设置入口 | 四套皮肤均可从主菜单打开。验证了取消、Esc 和关闭按钮。弹窗打开时，底层模式按钮不响应点击。 |
| 2. 持久化 | 应用主音量 37%、音效 71%、特效关闭、墨色。重新启动进程后四项一致。取消修改后保留上次应用值。主音量归零时全部静音，音效归零时背景音乐仍有增益。角色语音保留既有相对音量。暂停菜单的音效调整写入同一配置。 |
| 3. 换肤和扩展 | 设置里能连续预览四套皮肤。暂停时能当场换肤并继续对局。测试副本只添加一份配置和一张图片，第五套自动出现在第二页，可选择、保存并完成对局。 |
| 4. 旧皮肤保底 | 在缺少整个 `assets/skins/` 的测试副本中，分别保存「旧皮肤」和「墨色」再启动，两次都能使用旧皮肤完成本地双人。旧皮肤的 860 × 660 画面与基线布局一致，主菜单、对局、结算截图的 RGB 通道最大差值分别为 1、2、1（满值 255）。 |
| 5. 画面与资源 | 查看了四套皮肤的主菜单、设置、棋盘、HUD 和结算截图，并验证暂停、关卡与最终通关可绘制。入选素材和清单都从本地读取。原项目缺少的 `win.wav` 未发现运行时触发点。 |
| 6. 玩法 | 四套皮肤使用同一组棋步，均拒绝重复落子，黑方第 9 次有效落子五连。固定随机种子后 AI 均应手 `(6, 6)`，悔棋剩余 2 次。另验证快棋超时、暂停时间补偿、空格推进关卡和本机 TCP 互传落子。`board.py`、`ai.py`、`network.py`、`constants.py`、`main.py` 与基线哈希一致。 |
| 7. 文件和来源 | 清单见下。基线棋步、哈希和资源盘点见 [baseline.json](artifacts/ui-redesign/baseline.json)。 |

Windows 锁屏期间无法操作桌面鼠标，手动点验和扬声器试听待补。联机回环测试关闭连接时出现连接中止日志，双方落子收发已通过。使用现有打包配置成功生成 Windows 单文件 EXE，归档检查确认包含 10 个新增皮肤文件。

## 文件清单

| 文件 | 用途 |
| --- | --- |
| `app.py` | 设置入口、草稿事件、音量、暂停换肤和窗口接入。 |
| `renderer.py` | 旧皮肤渲染器，适配原画布的鼠标坐标和暂停菜单皮肤名称。 |
| `game_view.py` | 窗口与旧画布合成，主题切换、坐标映射、主题音效和联机地址界面。 |
| `themed_renderer.py` | 三套配置皮肤共用的菜单、棋盘、棋子、HUD、计时器、提示、暂停和结果渲染。 |
| `ui_widgets.py` | 绘制组件和设置面板，含滑块、开关、分页和编辑草稿。 |
| `ui_settings.py` | 设置默认值、校验和原子保存。 |
| `ui_themes.py` | 皮肤发现、配色、字体、资源路径校验和旧皮肤保底。 |
| `UI_REDESIGN_PLAN.md`、`UI_REDESIGN_REPORT.md` | 推进计划、用法、验收和来源清单。 |
| `artifacts/ui-redesign/baseline.json`、`baseline_*.png` | 原版棋步、哈希、资源盘点和菜单、对局、结算截图。 |
| `artifacts/ui-redesign/{jade_lattice,original,wood,ink}_*.png` | 本次改版的各主题画面。 |
| `.codebuddy/teams/wuziqi-upgrade/config.json`、`.codebuddy/teams/wuziqi-upgrade/inboxes/team-lead.json` | 已删除的两份空工具配置，游戏没有引用。 |

## 素材与新增皮肤

图像均来自用户提供的本地素材。保留宽高比，超出 1600 × 1000 的资源缩小至该范围。运行时根据用途裁切并叠加主题色。

| 项目路径 | 原始来源与用途 |
| --- | --- |
| `assets/skins/jade_lattice/theme.json` | 新皮肤配置。青绿、细金线和窗棂，使用微软雅黑 UI、等线、Bahnschrift。 |
| `assets/skins/jade_lattice/menu_hero.jpg` | `E:\UI素材\界园\pic_rogue_5_11.png`，主菜单。 |
| `assets/skins/jade_lattice/match_scene.jpg` | `E:\UI素材\界园\pic_rogue_5_18.png`，对局与结算。 |
| `assets/skins/wood/theme.json` | 木色配置。暖木、暖光和木纹，使用楷体、微软雅黑 UI、Bahnschrift。 |
| `assets/skins/wood/menu_hero.jpg` | `E:\UI素材\70_g2_tjlibrary.png`，主菜单。 |
| `assets/skins/wood/match_scene.jpg` | `E:\UI素材\70_g5_tjtopfloor.png`，对局与结算。 |
| `assets/skins/ink/theme.json` | 墨色配置。冷灰、留白和斜墨纹，使用宋体、微软雅黑 UI、Consolas。 |
| `assets/skins/ink/menu_hero.jpg` | `E:\UI素材\70_g11_oldpavilion.png`，主菜单。 |
| `assets/skins/ink/match_scene.jpg` | `E:\UI素材\界园\pic_rogue_5_1.png`，对局与结算。 |
| `assets/skins/shared/undo.wav` | 0.26 秒的原创合成悔棋音。本地盘点和公开搜索暂未找到合适的主题音源，收到适合明日方舟主题的文件后可原位替换。 |
| 项目既有立绘、音乐、音效和语音 | 继续从原路径加载。配置皮肤重新裁切立绘，用在 HUD 和结算。旧皮肤只使用既有素材。 |

字体使用 Windows 系统字体。程序绘制纹样、棋子和控件，颜色取自主题配置。

把 `theme.json` 和素材放进 `assets/skins/<skin-id>/` 并重启即可新增皮肤。目录 ID 和文件名使用小写字母、数字和下划线，目录 ID 以字母开头。可以复制现有配置，再改 `name`、`caption`、`order`、`colors`、`fonts`、`motif` 和 `art`。`art.menu` 为主菜单图，`art.match` 可选。字体角色 `display`、`body`、`number` 可写字体族列表，也可以写包含 `file`、`families`、`scale` 的对象。`scale` 可取 0.85 至 1.12。所有资源路径均相对主题目录，解析后的路径需位于 `assets/skins/` 下。单文件打包版也识别 exe 同级目录里的 `assets/skins/`。
