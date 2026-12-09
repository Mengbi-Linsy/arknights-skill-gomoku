# 《岁影弈》下一智能体交接：界园绿粉新皮肤

更新时间：2026-12-07（已落盘第五套皮肤 `dreamcore_jieyuan` 并完成回归）

> **2026-12-07 增量进展摘要**：已完成第五套独立中式梦核绿粉界园皮肤 `dreamcore_jieyuan`（名称「界园梦核」、副标题「绿粉幻境」、`order: 50`，位于设置皮肤分页第 2 页）。独立目录为 `assets/skins/dreamcore_jieyuan/`（含 3 张通过内置 `image-generator` 生成的原创位图与 19 张复制自本地界园官方素材的 UI 图层），独立绘制适配层为 `dreamcore_ui.py`。旧 `jade_lattice` 目录与 14 项登记素材哈希完全保持原样，`original` / `wood` / `ink` 与默认皮肤 `jade_lattice` 均保留。详细设计、素材清单（含 Prompt 与 SHA256）及验收截图见 `docs/design/DREAMCORE_STUDY.md`、`docs/design/DREAMCORE_ASSET_MANIFEST.json` 与 `docs/design/VISUAL_QA.md`（第三轮）。

项目：`E:\skill-based-gomoku`

交接目的：在现有皮肤库中**新增**一套绿—粉红界园新皮肤，复用已有素材、Figma 研究板、官网参考、代码骨架、截图和验收结论，同时允许下一智能体使用图片生成 skill/MCP 并自行探索视觉方向。

> 本任务是**增量新增皮肤**，不是覆盖或替换现有 `jade_lattice`。现有 `original`、`jade_lattice`、`wood`、`ink` 都要留在皮肤库中，新皮肤作为独立 key、独立目录和独立素材集加入；允许复用现有代码、组件和素材，但不得改动或删除原界园皮肤的可见效果。新皮肤可以重新组织页面、字体、边框、控件和装饰，唯一不能牺牲的是玩法行为、原版保底、设置持久化和最终视觉验收。

## 1. 接手时先做什么

不要把整个项目或 `E:\UI素材` 重新审计一遍。先读本文件，再按下面的最小阅读顺序进入工作：

1. 本文。
2. `docs/design/HANDOFF.md`：上一轮工作摘要。
3. `docs/design/VISUAL_QA.md`：已经验过的画面、行为、缺口。
4. `docs/design/ASSET_MANIFEST.json`：当前界园皮肤的可追溯素材和哈希。
5. `docs/design/JIEYUAN_STUDY.md`：已有的官网、本地素材和 Figma 研究结论。
6. `assets/skins/jade_lattice/theme.json`：主题配置、字体、角色和资源角色。
7. 需要生成或编辑位图时，读 `C:\Users\13957\.codex\skills\.system\imagegen\SKILL.md`。
8. 需要动代码时再读 `ui_themes.py`、`themed_renderer.py`、`event_ui.py`、`ui_widgets.py`、`app.py`、`game_view.py`。

先看截图比逐个打开图片更省时间：

- `artifacts/design/jieyuan_v2_golden_menu.png`
- `artifacts/design/jieyuan_v2_settings.png`
- `artifacts/design/jieyuan_v2_match.png`
- `artifacts/design/jieyuan_v2_pause.png`
- `artifacts/design/jieyuan_v2_result.png`
- `artifacts/design/jieyuan_v2_character_grid.jpg`
- `artifacts/design/jieyuan_v2_golden_compare_1440.png`
- `artifacts/design/jieyuan_figma_study.png`
- `artifacts/design/reference_candidates.jpg`
- `artifacts/design/ui_candidate_atlas.jpg`

已有研究工作流可直接复用，不要从零重建：

- 官网审计：`docs/design/JIEYUAN_STUDY.md`
- 官网入口：https://ak.hypergryph.com/is/gardenofgrotesqueries
- Figma 研究板导出：`artifacts/design/jieyuan_figma_study.png`
- 现有界面切片与对照：`artifacts/design/slices_*.png`、`artifacts/design/jieyuan_v2_*.png`

只有当现有资料无法支持新设计，或用户提供了明确的 Figma 文件/节点时，才重新打开官网或 Figma MCP。不要因为文件名叫 `jieyuan_figma_study.png` 就假设存在可编辑的 Figma URL；没有精确 URL 时使用现有导出和官网截图作为证据即可。

当前窗口和逻辑画布是 Windows 桌面版 1280 × 720，窗口可缩放。实际验收重点是 960 × 540、1280 × 720、1440 × 900；不要另外实现浏览器或手机游戏客户端。

## 2. 工作区现场

当前不是干净分支。接手后先执行只读的 `git status --short`，把它当作现场记录，不要使用 `git reset --hard`、`git checkout --`、清空未跟踪文件或覆盖用户现有改动。

当前 Git 起点是 `master` 的 `c01f404`。工作区中已有上一轮未提交和未跟踪的 UI、素材、截图与文档，主要包括：

- 已修改的表现层文件：`app.py`、`constants.py`、`game_view.py`、`themed_renderer.py`、`ui_themes.py`、`ui_widgets.py`。
- 新增或未跟踪的 UI 模块：`ui_settings.py`、`ui_viewport.py`、`event_ui.py`、`debug_tools.py`。
- 主题目录：`assets/skins/jade_lattice/`、`assets/skins/wood/`、`assets/skins/ink/`、`assets/skins/shared/`。
- 角色、背景、音频、参考截图和设计文档。
- 一些 `.pyc` 和构建缓存是测试产物，不应作为设计文件读取或提交；除非用户明确要求清理，不要花时间处理它们。

上一轮最后记录的错误是模型服务额度错误（403），不是项目代码异常。不要因为看到这条记录就认为当前代码无法运行。

## 3. 已确认的产品约束

这些是前一轮已经明确过的需求，不要重新从头提问，除非当前实现出现无法从代码判断的冲突。

| 项目 | 已确认结论 |
| --- | --- |
| 平台 | Windows 桌面 Pygame；1280 × 720 逻辑画布，窗口可缩放；验收 960 × 540、1280 × 720、1440 × 900。 |
| 技术栈 | Python 3.12 + Pygame 2.6.1；不要迁移到 Web 框架。 |
| 启动方式 | `.\.venv\Scripts\python.exe -B main.py`。 |
| 设置入口 | 主菜单可见的「设置」按钮，打开面板；设置面板需要可关闭。 |
| 设置项 | 主音量、音效音量、对局特效占位开关、皮肤切换。前三项可修改并持久化。 |
| 设置交互 | 主菜单内即时预览皮肤；「应用」保存；「取消」、关闭按钮和 Esc 撤销本次编辑。暂停菜单的音效值与主菜单共用。 |
| 对局特效 | 只作为可切换、可持久化的占位项，当前不接实际特效。 |
| 保底皮肤 | 必须保留 `original`（旧皮肤／原版）；它的显示和玩法不能依赖新增皮肤素材；新增皮肤全部移走后仍能启动并完成对局。 |
| 当前皮肤列表 | 现有四套必须保留：`original`、`jade_lattice`（新皮肤／界园）、`wood`、`ink`。本次新增第五套独立的界园绿粉皮肤；不要重命名、覆盖、替换或删除 `jade_lattice`。 |
| 新皮肤定位 | 与旧界园皮肤并列出现在设置/暂停皮肤列表中；拥有独立 `skin_id`、主题目录、素材和截图。可复用旧皮肤素材与布局，但必须让用户能随时切回旧界园。 |
| 新皮肤输入 | 主题围绕界园，用户给出绿—粉红作为色彩起点。构图、字体、边框、图形语言、氛围和具体视觉方案由下一智能体参考素材后自行探索，不在交接阶段预设。 |
| 视觉范围 | 主菜单、设置、棋盘、棋子、HUD、技能提示、暂停、环境公告、联机输入、关卡结算和最终结算都要统一。 |
| 授权范围 | 用户此前选择本地试玩；不要自行把素材或成品声明为可公开商用。若要公开发布，先重新确认素材授权。 |

### 需要复验的一个交互点

之前对暂停菜单有过“保留背景音乐和棋盘控制，音效音量与主菜单共用”的选择，但当前界园截图的暂停面板主要显示主音量／音效／皮肤，未显示原版棋盘样式控制。接手时请把它当作**现有实现的待复核点**，而不是默认正确：

- 如果新增第五套皮肤，明确暂停菜单仍能显示皮肤切换或原版棋盘选择，并确认新增项不会把原有选项挤出或遮挡。
- 如果重新设计暂停菜单，确保音量控制仍写入同一份持久化设置，且不遮挡“继续游戏”“回主菜单”“退出游戏”等关键操作。

## 4. 现有实现哪些地方值得复用

### 代码骨架

| 文件 | 可复用内容 | 备注 |
| --- | --- | --- |
| `ui_settings.py` | 四项设置的默认值、校验和原子保存；`SUI_GOMOKU_SETTINGS` 可覆盖配置路径，适合测试。 | 新皮肤只需保存皮肤 key，不要把玩法状态塞进设置。 |
| `ui_themes.py` | 从 `assets/skins/*/theme.json` 动态发现主题、颜色/字体/图片校验、`original` 保底、角色映射。 | `event_ui` 目前是布尔开关；新皮肤若需要不同的 UI 语法，建议扩展为可路由的 adapter/样式 ID，而不是把逻辑硬塞进现有界园判断。 |
| `event_ui.py` | 当前界园的活动式按钮、切角框、纸面、衬底、选择光和控件布局。 | 可以参考其“素材驱动 + 统一几何”的做法；新皮肤不一定要沿用它的绿色调或八角风格。 |
| `themed_renderer.py` | 主菜单、棋盘、棋子、HUD、技能、计时器、暂停、公告、关卡/最终结算的共享绘制骨架。 | 若新皮肤重新定义布局，可以在这里抽象页面层；不要让新主题和旧主题互相污染。 |
| `ui_widgets.py` | 通用按钮、文字、面板、滑块、开关、设置编辑器和分页。 | 字体、颜色应由主题提供；新皮肤仍可定制控件外观。 |
| `app.py` | 设置事件、实时预览、应用/取消、音量、暂停换肤、主循环。 | 尽量只改表现层；不要重写棋盘、AI、胜负和网络状态机。 |
| `game_view.py` | 旧渲染器与新主题渲染器的路由、窗口坐标映射、主题切换、联机输入框。 | 新增主题时先看这里的 `select`/`themes`/`ui` 路由。 |
| `ui_viewport.py` | 逻辑画布缩放和鼠标坐标换算。 | 新布局也应保持逻辑 1280 × 720 的坐标契约，或明确重算所有点击区域。 |

### 主题数据

`assets/skins/jade_lattice/theme.json` 已经示范了可数据化的字段：

- `name`、`caption`、`order`、`motif`
- `event_ui`
- `menu_music`
- `colors`
- `fonts`：`display`、`event_title`、`body`、`number`
- `art`：菜单、对局、背景、按钮、选择光、装饰、框架、图标等
- `characters`：13 个关卡的角色名、portrait/large/scene 和裁切焦点

如果新皮肤只需要一套新的颜色、字体和背景，可以直接新增主题目录；如果新皮肤需要全新的构图和控件语言，建议同时新增一个 UI adapter 或新的 renderer 分支。不要为了“复用”而把新风格做成界园的换色版。

### 角色与音乐

`assets/skins/jade_lattice/theme.json` 已映射重岳、年、夕、黍、望、颉、易、绩、均、令、余及隐藏/测试关。角色资源仍在 `assets/`，主题音轨包括：

- `assets/sounds/jieyuan_main.mp3`
- `assets/sounds/jieyuan_boss.mp3`

这些可以作为角色卡、HUD、结算和音频的可复选项。新皮肤也可以使用自己的角色裁切和音乐，但不要改动角色规则或关卡数值。

## 5. 可复用素材，不是强制素材

现有素材可以分三层使用：

1. **已经入包并验证过的界园主题资源**：`assets/skins/jade_lattice/ui/`，以及 `menu_hero.jpg`、`match_scene.jpg`。这些已被当前主题路径引用，改造成新主题时可直接复制到新主题目录。
2. **活动 UI 原始素材**：`E:\UI素材\界园\rglktp_rogue_5add\`，包括按钮、选择光、框架、关闭/确认图标、暗底、颗粒和云纹。适合做切角控件、状态层和弹窗。
3. **活动和场景大图**：`E:\UI素材\界园\bg_zone_1.png`、`bg_zone_2.png`、`bg_zone_3.png`、`bg_zone_5.png`、`bg_zone_6.png`，以及根目录的 `bg_trans_red*.png`、`pattern.png`、`bigpattern_color.png`、`main_bg.png`、`result_nice_copper_back.png`、`frame_glow.png` 等。

建议先看以下缩略对照，而不是递归读完整个素材库：

- `artifacts/design/reference_candidates.jpg`
- `artifacts/design/ui_candidate_atlas.jpg`
- `artifacts/design/jieyuan_v2_character_grid.jpg`

素材使用注意：

- 优先使用不带 `$0` 的规范文件名；带 `$0` 的通常是导出的重复或变体。
- 新素材入包前记录尺寸、透明通道、用途、可用画面、裁切规则和来源；可以沿用 `docs/design/ASSET_MANIFEST.json` 的字段。
- 不要把素材原图直接覆盖现有界园资源。为新皮肤建独立目录，避免无法切回旧皮肤。
- 角色图片目前从 `ASSET_DIR` 的根目录按裸文件名读取，主题目录资源则受 `theme.json` 相对路径约束；改 schema 时同步更新加载器。

## 6. 只提供参考入口，由下一智能体自行探索

不要根据本文件替新皮肤预设完整视觉方案。下一智能体应当自行选择少量高质量参考、观察、取舍并形成设计方向。

### 必须知道的事实

- 新皮肤是现有皮肤库中的独立第五套，主题围绕界园。
- 用户给出的色彩起点是绿—粉红。
- 现有 `jade_lattice` 必须保留，新皮肤不能被做成对旧目录的覆盖。
- 布局、字体、边框、纹理、画面节奏、装饰密度和交互视觉都由下一智能体探索决定。

### 可直接参考的资产

| 类型 | 路径 |
| --- | --- |
| 已有界园成品与主题配置 | `assets/skins/jade_lattice/`、`assets/skins/jade_lattice/theme.json` |
| 已入包 UI 切图 | `assets/skins/jade_lattice/ui/` |
| 角色、场景与音频 | `assets/`、`assets/sounds/` |
| 活动原始素材 | `E:\UI素材\界园\`、`E:\UI素材\界园\rglktp_rogue_5add\` |
| 根目录补充素材 | `E:\UI素材\` 中与场景、活动界面、花纹、框架、按钮、红色/绿色氛围相关的文件 |
| 已做官网审计 | `docs/design/JIEYUAN_STUDY.md` |
| 已有 Figma 研究板 | `artifacts/design/jieyuan_figma_study.png` |
| 素材候选总览 | `artifacts/design/reference_candidates.jpg`、`artifacts/design/ui_candidate_atlas.jpg` |
| 现有界面证据 | `artifacts/design/jieyuan_v2_*.png`、`artifacts/ui-redesign/` |
| 官网 | https://ak.hypergryph.com/is/gardenofgrotesqueries |

### 建议的探索方式

- 先选 4–8 个代表性参考，不要重新扫完整素材库。
- 从官网、Figma 研究板、旧界园截图和原始 UI 素材中自行提炼可执行的视觉规则。
- 需要更完整的设计板时，再使用 Figma；需要补充缺失位图时，再使用图片生成。
- 最终方案应能说明每个关键视觉选择来自哪个参考或哪个明确的原创决策。

## 7. 图片生成 skill/MCP 与 Figma 工作流

新皮肤可以使用图片生成能力补齐原创视觉，不要把“复用旧资产”误解成“只能拼旧图”。具体生成什么由下一智能体根据自己确定的设计方案决定。

### 先复用，再生成

优先顺序：

1. 复用 `assets/skins/jade_lattice/` 中已经入包、已验证的纹理、按钮、框架、角色图。
2. 从 `E:\UI素材\界园\rglktp_rogue_5add\` 挑选合适的官网/活动 UI 部件。
3. 复用已有官网审计、Figma 导出和截图证据。
4. 现有素材无法表达新皮肤的关键画面时，再使用图片生成补齐缺失位图。

生成图适合补充：

- 现有素材包中没有、但设计确实需要的背景或氛围图层。
- 原创纹理、装饰性纹样、透明切图和遮罩。
- 需要切图的边框、按钮底纹、选中光或弹窗衬底。
- 用于设计探索的整屏气质稿，但整屏稿必须拆成可实现的图层，不能直接把概念图当作游戏截图交付。

生成图不适合替代：

- 已存在且清晰的官方角色立绘、活动 Logo、文本和可读取的 UI 图标。
- 简单的几何图标、确定性的按钮形状或代码自绘图形。
- 任何需要逐像素精确对齐的官方 UI 元素；这些优先复用原素材或代码绘制。

### 工具规则

1. 先完整读取 `C:\Users\13957\.codex\skills\.system\imagegen\SKILL.md`。
2. 默认使用内置 `image_gen` 工具/MCP；不要自行切换到需要 `OPENAI_API_KEY` 的 CLI 路径。
3. 需要透明按钮、花枝、遮罩或装饰时，明确要求真实透明背景，并检查输出的 alpha 通道。
4. 使用官网截图、Figma 导出或旧界园截图作为风格/构图参考时，先用 `view_image` 让图片进入上下文，并在生成指令中明确标注它们是“风格参考”还是“编辑目标”。
5. 生成结果必须落到项目内，例如 `assets/skins/<skin_id>/generated/` 或 `ui/`，不能只留在 `$CODEX_HOME/generated_images/`。
6. 每张最终生成的资产都记录：最终 prompt、工具模式、来源/参考图、尺寸、透明性、用途、哈希和最终路径。
7. 生成图不能覆盖旧界园的原始素材；使用新文件名或新版目录。
8. 生成结果先做视觉检查，再接入代码；不要因为“生成了”就默认可用于界面。

### Figma 与官网

- 现有 `artifacts/design/jieyuan_figma_study.png` 是研究板导出，不等同于可编辑 Figma 文件。没有精确 Figma URL 或节点时，不要调用 Figma MCP 假装读取。
- 如果用户提供了明确的 Figma 文件/节点，可按 Figma MCP 流程导出设计上下文、截图和资源，但不要重新建立一套重复研究板。
- 官网用于补充参考，按需查看具体场景/活动页并截图；不要重跑整个官网素材审计。

## 8. 推荐的落地顺序

这是一个省 token 的路线，不是必须照抄的流程。若智能体决定重构现有实现，先说明理由和影响面，再改代码。

1. **自主定风格**：从官网、Figma 研究板、现有界园皮肤和原始素材中选择少量参考，自行提炼 4–8 条视觉规则；本文件不预设具体风格。
2. **列出复用与新增资产**：先将可复用的旧界园控件、角色图和活动素材列出来，再决定哪些画面需要图片生成。不要先批量生成。
3. **做一张黄金界面**：优先主菜单或对局界面，不要先批量改所有屏幕。用实际 Pygame 渲染截图，确认焦点、棋盘、按钮和字体。
4. **建独立主题**：新增 `assets/skins/<skin_id>/`，写 `theme.json`，已有 `jade_lattice` 保持原样；把生成素材放在独立 `generated/` 或 `ui/` 子目录。
5. **决定扩展方式**：
   - 只需要换色/换图：直接复用 `theme.json` 和当前 `event_ui`。
   - 需要新控件语法：把 `event_ui` 抽象为 adapter，保留 `JieyuanUI` 作为已实现方案，新增新皮肤的 UI kit。
   - 需要新布局：在 `themed_renderer.py` 增加页面适配层；不要让旧主题的硬编码坐标成为新主题的隐性约束。
6. **扩展全部画面**：主菜单、设置、暂停、棋盘/HUD、技能提示、公告、联机输入、关卡结算、最终结算。每完成一片就截图，不要到最后一次性验收。
7. **回归**：至少检查 `original`、现有界园、木色、墨色和绿粉新皮肤；新增皮肤不能让旧套件出现布局或点击回归。
8. **更新交接材料**：新增 `docs/design/<skin>_STUDY.md`（若有新审计）、更新素材清单、截图验收和下一轮交接。

## 9. 验收清单

### 功能

- [ ] 主菜单有可见「设置」，打开/关闭不遮挡关键操作。
- [ ] 设置面板包含主音量、音效音量、对局特效开关、皮肤切换。
- [ ] 主音量和音效音量可改、可拖动、重启后保留。
- [ ] 对局特效开关可切换、可持久化，当前不触发实际玩法特效。
- [ ] 皮肤切换有即时预览；应用保存；取消/关闭/Esc 撤销本次编辑。
- [ ] 原版保底皮肤不依赖新增素材，仍能启动并完成对局。
- [ ] 设置与暂停皮肤列表同时保留现有界园 `jade_lattice` 和新增绿粉皮肤，二者可来回切换，旧界园外观不被新皮肤覆盖。
- [ ] 新皮肤与现有 skins 可来回切换，无残留样式、无失效路径。
- [ ] 暂停菜单的音量、换肤和对局操作互不遮挡，音效值与主菜单一致。

### 视觉

- [ ] 主菜单、设置、棋盘、HUD、技能提示、暂停、公告、联机、关卡结算和最终结算使用同一套字体、边框、纹样和配色体系。
- [ ] 新皮肤符合“界园、绿—粉红”这一输入，且视觉上明显区别于现有 `jade_lattice`。
- [ ] 官网、Figma、本地素材与生成素材的用途和来源有清楚记录。
- [ ] 棋盘 15 × 15 交点、棋子、最后落点、冻结/种子等状态可辨认。
- [ ] 角色裁切正确，HUD、提示和结算没有文字溢出或遮挡。
- [ ] 新皮肤在 960 × 540、1280 × 720、1440 × 900 下无横向溢出、点击错位或关键内容被裁切。
- [ ] 没有默认控件、占位图、未替换旧图标和明显失配的字体。

### 回归

- [ ] `original` 在缺少 `assets/skins/` 的副本中仍能启动并完成一局。
- [ ] 移除或破坏绿粉新皮肤资源后，应用仍能回退到 `original` 或保留旧界园，不能影响其它皮肤启动。
- [ ] 棋盘规则、AI 应手、胜负判定、悔棋、快棋计时、暂停补时、关卡推进和本机 TCP 联机行为不变。
- [ ] 新主题资源移走时，游戏能回退或明确报出可恢复错误，不能崩溃。
- [ ] 截图和测试结果写入 `docs/design/VISUAL_QA.md` 或新的验收文档。

## 10. 启动、测试和构建

已确认当前虚拟环境是 Python 3.12.10、Pygame 2.6.1：

```powershell
Set-Location E:\skill-based-gomoku
.\.venv\Scripts\python.exe -B main.py
```

测试设置持久化时使用临时路径，避免污染用户真实设置：

```powershell
$env:SUI_GOMOKU_SETTINGS = Join-Path $env:TEMP "sui-gomoku-newskin-test.json"
.\.venv\Scripts\python.exe -B main.py
```

快速检查 Python 语法和补丁格式：

```powershell
.\.venv\Scripts\python.exe -B -c "import ast, pathlib; [ast.parse(p.read_text(encoding='utf-8'), filename=str(p)) for p in pathlib.Path('.').glob('*.py')]"
git diff --check
```

`dist/main.exe` 是上一轮留下的构建产物；当前 `.venv` 没有 PyInstaller 模块，不要在未确认依赖的情况下花时间重复打包。若需要重新构建，先记录环境差异，不要删除现有 `dist`。

## 11. 已知坑位

- `ui_themes.py` 当前只接受 `motif` 为 `lattice`、`grain`、`ink`；新皮肤若使用别的 motif，要同步扩展校验。
- `event_ui: true` 要求 `EVENT_ART` 中的全部角色资源齐全，否则主题会被跳过。新增主题不要只放半套图。
- 当前 `DEFAULT_SKIN` 是 `jade_lattice`。新皮肤默认作为第五套保存并显示，必须保留旧界园；如果用户之后明确要求设成首次启动默认，再同步修改默认值、截图和文档。
- `jade_lattice` 当前使用 `order: 10`。新皮肤选一个新的 `order` 和 `skin_id`，不要复用或覆盖旧目录。
- `SettingsEditor.page_size` 当前为 4。新增第五套皮肤后，设置面板会进入第二页；必须确认分页箭头清楚可见、可点击，用户能找到新皮肤，而不是以为它没有加载。
- 原版画面不是直接占满 1280 × 720，而是在逻辑画布中居中显示约 860 × 660 的旧画布；任何全屏布局都不能破坏原版合成和坐标换算。
- 现有自动检查很多是上一轮临时脚本，仓库没有正式 test 目录；不要陷入“寻找一个不存在的测试套件”。先复用已有截图，再写针对本次改动的短测试。
- 图片生成结果不是免验收素材。检查边缘、透明通道、文字、颜色溢出和与 Pygame 缩放后的清晰度；需要透明切图时必须使用真正透明背景。
- 生成资产必须进入新皮肤目录并在素材清单中登记，不能只引用 `$CODEX_HOME/generated_images/` 或临时文件。
- 项目根目录的 `.pyc`、`build`、`dist`、截图和未跟踪素材可能很多；只读取与当前皮肤相关的路径，避免把 token 用在缓存和重复素材上。

## 12. 交付结果

至少提交：

1. 新皮肤的唯一 `skin_id`、配置、素材目录和生成素材清单；现有 `jade_lattice` 目录和可见效果保持不变。
2. 新皮肤主菜单、设置、对局、HUD、暂停、结算的截图。
3. 与旧界园和前几套皮肤的差异说明，以及本地/官网/Figma/图片生成素材各自的来源和授权范围。
4. 实际运行的命令、回归结果和未解决差异。
5. 更新后的 `docs/design/VISUAL_QA.md`、素材清单和本交接文件。

不要用“整体像”“基本完成”代替验收证据。未验证的地方要明确写成待验证项。

## 13. 可直接发给下一位智能体的引语

```text
你接手 E:\skill-based-gomoku 的《岁影弈》皮肤库扩展。先读 NEXT_AGENT_HANDOFF.md，再按其中列出的最小清单查看现有界园皮肤、官网审计、Figma 研究板、截图和原始 UI 素材。不要从零扫描整个项目或整个 E:\UI素材，也不要重做已完成的官网与 Figma 全量审计。

任务是在现有皮肤库中新增一套独立的绿—粉红界园皮肤，不是覆盖或替换现有 jade_lattice。original、jade_lattice、wood、ink 必须保留，新皮肤使用独立 skin_id 和素材目录，并出现在设置的皮肤分页中。现有 Python/Pygame 骨架、界面素材、Figma 研究板、官网参考、角色映射和截图都可以复用，但新皮肤的具体视觉、布局和实现方式由你参考这些资料后自行探索。

参考入口见 NEXT_AGENT_HANDOFF.md 第 1、6 节，主要包括：
- docs/design/JIEYUAN_STUDY.md
- artifacts/design/jieyuan_figma_study.png
- artifacts/design/reference_candidates.jpg
- artifacts/design/ui_candidate_atlas.jpg
- assets/skins/jade_lattice/ 与 E:\UI素材\界园\
- https://ak.hypergryph.com/is/gardenofgrotesqueries

允许并鼓励使用图片生成 skill/MCP 补齐你自己设计所需的原创位图。先读 C:\Users\13957\.codex\skills\.system\imagegen\SKILL.md，默认使用内置 image_gen。生成结果必须进入新皮肤目录，并记录用途、最终 prompt、尺寸、透明性、路径和来源；不能覆盖旧界园素材。

先自主确定视觉方向，再做黄金界面并运行截图。最后必须回归 original、旧 jade_lattice、wood、ink 和新皮肤，并验证皮肤切换、设置持久化、缺素材回退和核心玩法。未验证完成前不要使用“完成”或“已还原”。
```
