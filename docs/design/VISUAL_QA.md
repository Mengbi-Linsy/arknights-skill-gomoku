# 岁影弈 · 界园皮肤截图验收

## 第四轮：`dreamcore_jieyuan` 粉主绿辅全面重构验收（V2 定稿）

在不修改 `original`、旧 `jade_lattice`（14 项素材 SHA256 100% 不变）、`wood`、`ink` 的前提下，将独立第 5 套皮肤 `dreamcore_jieyuan`（`界园梦核 · 粉青幻境`，`order: 50`）全面重构为**粉为主、绿为辅（樱瓷粉 + 烟灰青瓷）**的纯 Pygame 原生渲染引擎。设计设定与素材清单见 [岁家视觉设定圣经](SUI_FAMILY_ART_BIBLE.md)、[Figma 设计系统规范](FIGMA_DESIGN_SYSTEM_RULES.md) 与 [界园梦核素材清单](DREAMCORE_ASSET_MANIFEST.json)。

| 画面 | 验收要点与实机 Pygame 截图证据 |
| --- | --- |
| 主菜单与交互动效 | 开场 1.0 秒 5 部件真实荷花绽放 + 背后 360° 星莲光晕、F1 秦汉小篆「岁陵」雕瓷圆印、`MaShanZheng`「岁 影 弈」、四大祠堂与正下方 T2 游园入场票券 1 对 1 悬停柔光联动、点击 380 ms「小篆朱印已验票 → 副券沿齿孔倾转撕落淡出」动效、右上雕瓷「设置」「退出」。[荷花绽放四帧](../../artifacts/design/dreamcore_v2_menu_lotus_strip.png) · [主菜单悬停](../../artifacts/design/dreamcore_v2_menu_hover.png) · [检票撕副券](../../artifacts/design/dreamcore_v2_menu_tear.png) |
| 五大主线关卡对局 | 居中 15×15 樱瓷玉枰（`Rect(344, 52, 616, 616)`，原点 `(372, 80)`，`CELL_SIZE = 40`）、D2 错位双立绘协同、全员统一 `LongCang` 主题色大名与 `FZ_XiaoZhuan` 单字刻章、清雅克制主题诗牌配 6× 超采样精绘一一对应小贴图、重岳改沉稳乌檀古棕配「朔」印、望配高对比黑白围棋子与快棋倒计时、右翼 M4-A 水平雕瓷技能符牌与冰冻/炸弹瞄准/播种显示。[第一关·重岳](../../artifacts/design/dreamcore_v2_match_chongyue.png) · [第二关·年](../../artifacts/design/dreamcore_v2_match_nian.png) · [第三关·夕（冰冻+瞄准）](../../artifacts/design/dreamcore_v2_match_dusk.png) · [第四关·黍（种子）](../../artifacts/design/dreamcore_v2_match_shu.png) · [第五关·望（黑白围棋+快棋）](../../artifacts/design/dreamcore_v2_match_wang.png) |
| 扩展角色、PvP 与 6 技能公告 | 验证令/余 D2 双立绘、易单立绘优雅回退、本地双人「黑白对弈」莲华左翼、Debug 全 6 技能动态间距与居中天灾公告横幅/五连高亮。[令/余/易/PvP](../../artifacts/design/dreamcore_v2_match_ling_yu_yi_pvp.png) · [6 技能与天灾公告](../../artifacts/design/dreamcore_v2_match_debug6_notice.png) |
| P5 雕云明窗全套弹窗 | 樱瓷雕云曲角明窗 + 窗外 100% 完整无截断粉青动态山峦与流云，覆盖设置分页（`1/2 ↔ 2/2`）、暂停菜单、明底联机地址输入框、关卡通关/全部通关/挑战未过结算及 Debug 关卡面板。[设置 P1](../../artifacts/design/dreamcore_v2_settings_p1.png) · [设置 P2](../../artifacts/design/dreamcore_v2_settings_p2.png) · [暂停](../../artifacts/design/dreamcore_v2_pause.png) · [联机输入](../../artifacts/design/dreamcore_v2_network.png) · [结算与 Debug](../../artifacts/design/dreamcore_v2_results_and_debug.png) |
| 多分辨率与四套旧皮肤回归 | `WindowViewport` 验证 960×540、1280×720、1440×900 渲染与居中棋盘交点往返换算（1440×900 上下留边不触发点击）；同步回归 `original`、`jade_lattice`、`wood`、`ink` 零污染。[960×540](../../artifacts/design/dreamcore_v2_viewport_960x540.png) · [1280×720](../../artifacts/design/dreamcore_v2_viewport_1280x720.png) · [1440×900](../../artifacts/design/dreamcore_v2_viewport_1440x900.png) · [四套旧皮肤回归](../../artifacts/design/legacy_4skins_regression.png) |

### 第四轮自动化回归结果

使用 `.\.venv\Scripts\python.exe -B`（`SDL_VIDEODRIVER=dummy` + 隔离临时 `SUI_GOMOKU_SETTINGS`，零 PIL/numpy 运行时依赖）全部通过：
- **语法检查**：根目录 17 个 `.py` 文件 `ast.parse` 全部通过。
- **旧界园资产零污染**：`docs/design/ASSET_MANIFEST.json` 登记的 14 项 `jade_lattice` 素材 SHA256 100% 与原值一致。
- **五套皮肤发现与缺素材回退**：5 套皮肤全部正确发现；空 `skins/` 目录仅保留 `original` 且正常完成主菜单/棋盘/结算绘制；删除 `dreamcore_jieyuan/generated/horiz_talisman_plate.png` 后自动跳过受损皮肤且其余 4 套不受影响；选择不存在皮肤 key 安全回退 `original`。
- **设置分页与持久化**：`1/2 -> 2/2` 分页、实时预览、Esc 撤销回退、滑块/开关调整与应用落盘重启读回全部通过。
- **棋盘坐标与核心玩法**：`dreamcore_jieyuan`（居中 `(372, 80)`）、`jade_lattice`（原位 `(105, 88)`）与 `original` 全 225 交点像素往返无偏差；祠堂/票券点击、右上设置与退出点击、380ms 撕副券状态机、五连胜负、悔棋/冰冻拦截/炸弹/播种蔓延与枯萎、AI 应手、快棋暂停补时及本机 TCP 双向 JSON 通信全部通过。

## 第三轮：新增第五套「界园梦核（绿粉幻境）」皮肤（`dreamcore_jieyuan`）

本轮在不改动 `original`、旧 `jade_lattice`、`wood`、`ink` 的前提下，新增独立第五套中式梦核绿粉主题皮肤 `dreamcore_jieyuan`（独立目录 `assets/skins/dreamcore_jieyuan/` 与独立适配器 `dreamcore_ui.py`）。设计说明与素材清单见 [界园梦核设计说明](DREAMCORE_STUDY.md) 与 [界园梦核素材清单](DREAMCORE_ASSET_MANIFEST.json)。

| 画面 | 验收要点与截图证据 |
| --- | --- |
| 黄金主菜单 | 全幅 16:9 绿粉中式梦核园林全景、青粉色散「岁影弈」标题与竖排「界园」印章、切角编号模式卡与 140ms 绿粉悬停扫光、左下可见「设置」按钮。[主菜单](../../artifacts/design/dreamcore_golden_menu.png) |
| 设置与分页 | 5 套皮肤自动触发 2 页分页（`1 / 2` 与 `2 / 2`），`<`/`>` 箭头在八角框内居中清晰；`dreamcore_jieyuan` 位于第 2 页；顺带修复了设置页「开启」开关文字宽度分支与底栏「本地开发工具 / 输入密码」重叠问题（旧界园同样受益）。[设置 P1](../../artifacts/design/dreamcore_settings_p1.png) · [设置 P2（界园梦核）](../../artifacts/design/dreamcore_settings_p2.png) · [旧界园设置回归](../../artifacts/design/jade_lattice_settings_p1_regress.png) |
| 棋盘、HUD 与技能 | 瓷青中心 + 外缘桃粉梦雾 15×15 棋盘、松墨黑子与珠光粉白子、桃粉最后落子与五连高亮、青冰冻格、嫩绿种子、夕与重岳角色青粉祥云光环、快棋 1.8s 倒计时与环境公告栏。[对局与技能选中](../../artifacts/design/dreamcore_match.png) · [快棋/五连/公告](../../artifacts/design/dreamcore_notice.png) |
| 暂停菜单 | 深松青粉雾面板、桃粉主按钮「继续游戏」、背景音乐/音效与语音（与主菜单持久化共用）/5 套皮肤循环切换、回到主菜单与退出游戏互不遮挡。[暂停](../../artifacts/design/dreamcore_pause.png) |
| 结算与联机 | 关卡通关（夕）、全部通关（望）、挑战未过（重岳）与网络对战地址输入弹窗均保持统一色散标题、绿粉切角边框与清晰对比度。[关卡通关](../../artifacts/design/dreamcore_result_clear.png) · [全部通关](../../artifacts/design/dreamcore_result_allclear.png) · [挑战未过](../../artifacts/design/dreamcore_result_lose.png) · [联机输入](../../artifacts/design/dreamcore_network.png) |
| 多分辨率缩放 | 通过 `WindowViewport` 实测 960 × 540、1280 × 720、1440 × 900 渲染与点击坐标往返校验，1440 × 900 上下留边不触发画布点击。[960 × 540](../../artifacts/design/dreamcore_viewport_960x540.png) · [1280 × 720](../../artifacts/design/dreamcore_viewport_1280x720.png) · [1440 × 900](../../artifacts/design/dreamcore_viewport_1440x900.png) |

### 第三轮自动化回归结果

使用 `.\.venv\Scripts\python.exe -B` 与隔离临时 `SUI_GOMOKU_SETTINGS` 执行并通过：
- 语法检查：全部根目录 `.py` `ast.parse` 通过；本次修改文件 `git diff --check` 零空白错误。
- 五套皮肤完整切换：`jade_lattice`、`original`、`wood`、`ink`、`dreamcore_jieyuan` 全部发现并完成主菜单、棋盘、HUD、暂停、公告与结算渲染及来回切换。
- 旧界园资产零污染：`docs/design/ASSET_MANIFEST.json` 中 14 项 `jade_lattice` 素材 SHA256 全部与原值一致。
- 设置交互与持久化：`1/2 -> 2/2` 分页点击、主菜单即时预览、Esc 撤销回退、开关与滑块修改及「应用」写入重启读回。
- 缺素材与保底回退：空 skins 目录下仅保留 `original` 且可正常完成主菜单/棋盘/结算绘制；删除 `dreamcore_jieyuan/generated/board_surface.png` 后自动跳过损坏皮肤且其余 4 套不受影响；选择不存在皮肤 key 安全回退 `original`。
- 核心玩法与联机：15×15 五连胜负、悔棋、冰冻落子拦截、AI 应手、本机 TCP 双向 JSON 通信、暂停菜单音效同步写盘与 5 皮肤循环、快棋暂停补时、关卡通关推进（第一关重岳 → 第二关年）均通过。
- 已知待观察项：因当前 `.venv` 无 PyInstaller，未重新打包 `dist/main.exe`（保留原有构建产物未动）。

## 第二轮

本轮按两张问题截图重新检查了配色、暂停边框和人物取景。[参考审计与 Figma 研究板](JIEYUAN_STUDY.md)

| 画面 | 复核结果 |
| --- | --- |
| 主菜单 | 岁影弈标题和四种模式在左，右侧围合亭松场景。模式悬停时青绿树影在 140 毫秒内加深。 [游戏截图](../../artifacts/design/jieyuan_v2_golden_menu.png) · [Playwright 参考对照](../../artifacts/design/jieyuan_v2_golden_compare_1440.png) |
| HUD 与人物结算 | 五个关卡分别读取旧皮肤对应背景。上身像按每个角色单独校准，圆纹和低透明度完整立绘放在后层。云纹避开结算操作提示。 [五人局部对照](../../artifacts/design/jieyuan_v2_portrait_detail.jpg) · [重岳 HUD](../../artifacts/design/jieyuan_v2_chongyue_hud.png) · [重岳结算](../../artifacts/design/jieyuan_v2_chongyue_result.png) |
| 设置与暂停 | 共用墨青底纹、切角双层边框和原素材帘纹。按钮底板降低饱和度，选中光层仍可辨。 [设置](../../artifacts/design/jieyuan_v2_settings.png) · [暂停](../../artifacts/design/jieyuan_v2_pause.png) |
| 提示与联机 | 操作和提示文字使用统一色板。 [联机弹窗](../../artifacts/design/jieyuan_v2_network.png) · [切片对照](../../artifacts/design/jieyuan_v2_compare_1440.png) |
| 窗口与回归 | Windows 原生窗口通过 960 × 540、1280 × 720、1440 × 900 下设置打开、选择模式和落子检查。也通过设置重启持久化、同棋谱回归、本地联机以及移走皮肤资产的旧皮肤回退。 |
| 构建 | 生成 Windows 单文件岁影弈.exe，包内登记的 14 个素材哈希与本地一致。DESIGN.md 校验 0 错误、0 警告。 |

浏览器以 1440、960 和 390 像素宽检查黄金界面对照页，以 1440 和 390 像素宽检查其它界面。实际游戏操作由 Windows 的 Pygame 事件测试覆盖。手机尺寸仅用于浏览器图片对照。

## 第一轮记录

本轮针对设置中的「新皮肤」。主菜单以 REF-01 为背景证据，以 REF-05 为控件证据。其它页面按 [参考审计](REFERENCE_AUDIT.md) 的验收表逐屏核对。

| 切片 | 第一轮发现与修正 | 最终证据 |
| --- | --- | --- |
| 黄金主菜单 | 第一轮题字与模式组分属两条对齐线，灰纹底上字色偏浅，青绿悬停覆盖不足。第二轮对齐题字，加深字色，按宽度等比取选中光层并裁切至按钮。亭松保持焦点。 | [第一轮对照](../../artifacts/design/golden_before_compare_1440.png) · [最终对照](../../artifacts/design/golden_compare_1440.png) · [游戏画面](../../artifacts/design/golden_menu.png) |
| 棋盘与 HUD | 拿掉新皮肤的通用角线与自绘纹样。棋盘用 REF-07 原颗粒图，HUD 的技能块使用 REF-05 灰纹底和选中光层。对局状态文字沿主轴对齐，选择反馈保持可辨。 | [第一轮](../../artifacts/design/slices_before_match.png) · [最终 HUD](../../artifacts/design/slices_match.png) · [技能选择](../../artifacts/design/slices_skill.png) |
| 设置与暂停 | 用 REF-07 面板贴图、REF-06 开关和选项八角框、REF-09 关闭图标。第一轮加减按钮的长底板缩得过薄，改用原八角框。面板底图与雾白合成后，底层内容不再透过控件。 | [第一轮设置](../../artifacts/design/slices_round1_settings.png) · [最终设置](../../artifacts/design/slices_settings.png) · [最终暂停](../../artifacts/design/slices_pause.png) |
| 公告与结算 | 公告直接使用活动提示底，结算用原面板底图和原云纹。结算标题使用游戏文本并保留角色插图与原来的继续方式。 | [公告](../../artifacts/design/slices_notice.png) · [关卡结算](../../artifacts/design/slices_result.png) |
| 联机输入 | 第一轮浅字落在粉白背景。改为纸面深字和对比明确的输入区。确认按钮带原确认图标。 | [第一轮](../../artifacts/design/slices_round1_network.png) · [最终](../../artifacts/design/slices_network.png) |
| 窗口缩放 | 实际 Windows SDL 窗口验证 960 × 540、1280 × 720、1440 × 900。保持 16:9 逻辑画布，点击换算到一致的菜单区域和棋盘交点。1440 × 900 的上下留边不会触发点击。 | [960 × 540](../../artifacts/design/viewport_960x540.png) · [1280 × 720](../../artifacts/design/viewport_1280x720.png) · [1440 × 900](../../artifacts/design/viewport_1440x900.png) |

Playwright 使用本机 Edge。黄金界面对照页在 1440、960、390 像素宽度检查图片加载与横向溢出。其余画面与素材的对照页在 1440 和 390 像素宽度检查加载、DOM 尺寸、HTTP 错误和页面报错。浏览器捕获的是 [对照页](../../artifacts/design/slices_compare_1440.png)。原生交互通过 Windows 下运行的游戏事件队列验证，手机宽度仅涵盖对照页。当前环境通过独立 Node 进程执行 Playwright。

回归测试通过四套皮肤同棋谱、一盘本地双人五连、同种子 AI 应手、悔棋、快棋超时和暂停补时、关卡推进、本机 TCP 互传、设置保存及重启读回。移走全部皮肤文件后可以从已保存的新皮肤回退，并用旧皮肤完成一局。原版画布对照的 RGB 最大通道差为 2/255。PyInstaller Windows 单文件构建成功。包内 11 个直接复用 PNG 的内容哈希与素材清单一致。

`DESIGN.md` 的语法检查为 0 错误、0 警告，DTCG 导出已核对颜色、字阶、间距。DTCG 导出不包含组件映射，组件规格保存在 `DESIGN.md`。

缺口为界园音量滑块原图与单独的按下帧。滑块沿用现有可拖动控件，按下使用当前的选中图层。素材中带有其他活动用途文字的图保留为审计证据。活动字体文件和精确字距无法由参考图确认，使用工程已有楷体、微软雅黑 UI 和数值字体。皮肤的下方四模式布局是本游戏的适配。未提供用于逐像素核对的完整活动页面或 Figma 画板。
