# 《岁影弈》Figma 设计系统与代码映射规范（Figma Design System Rules）

> [!NOTE]
> 本文档响应 `/mcp:figma_figma:create_design_system_rules`，严格遵循 `figma-create-design-system-rules` 七大章节规范，为《岁影弈》（`E:\skill-based-gomoku`）建立从 Figma 设计稿/变量/组件到 Python + Pygame 数据驱动皮肤体系的确定性落地规则。
> （透明说明：当前会话重启后远程 Figma MCP 工具暂未注入工具列表，若后续会话恢复挂载，可直接依据本规范通过 `create_new_file` / `use_figma` 一键同步线上 Figma 视觉研究板与 Variable Collection。）

---

## 1. Token Definitions（设计令牌定义）

本项目的全部视觉令牌采用**数据驱动的 JSON 清单**，位于 `assets/skins/<skin_id>/theme.json`，并由 [ui_themes.py](file:///E:/skill-based-gomoku/ui_themes.py) 在启动时自动发现、校验并注入 `Theme` 冻结数据类：

### 1.1 颜色令牌体系（Opaque Hex Only）
- `ui_themes.py` 强制要求 `theme.json` 中 `colors` 全部为**不透明 RGB 十六进制色**（`alpha == 255`），透明度一律由渲染器在组合层通过 `Surface(..., pygame.SRCALPHA)` 控制。
- 继承链路：`DEFAULT_COLORS` → `EVENT_COLORS`（`event_ui: true`）→ `DREAMCORE_COLORS`（`ui_style: "dreamcore"`）→ 皮肤 `theme.json` 覆写。
- **`dreamcore_jieyuan` 粉主绿辅核心语义令牌（建议 Figma Variable Collection: `JieyuanDreamcore/Colors`）**：
  - `background`: `#F7DCE6`（高明度柔樱粉雾舞台底）
  - `ink`: `#2E1E29`（黛梅深墨，正文/篆印/棋格核心对比色）
  - `panel`: `#FCEEF3`（暖樱宣瓷主面板底）
  - `raised`: `#F6D7E3`（次级浮层/未选卡片底）
  - `hover`: `#F2BFD2`（悬停桃晕高亮）
  - `line`: `#C7A3B2`（柔梅瓷细线）
  - `trim`: `#7FAEA2`（烟灰青瓷装饰辅边）
  - `pink`: `#E06E97`（主视觉樱绯强调色）
  - `pink_soft`: `#F9C6D8`（粉雾柔光过渡色）
  - `pink_deep`: `#5A263D`（深绯印章/强调字墨）
  - `accent`: `#639A8E`（清雅青瓷玉绿辅色，严禁高饱和荧光绿）
  - `text`: `#2E1E29`（亮瓷底深墨主文字，对比度 ≥ 8:1）
  - `muted`: `#6E5261`（次要说明黛紫灰）
  - `on_accent`: `#FFF8FA`（深绯/青瓷按钮反白文字）
  - `board`: `#F9E9EE`（粉瓷玉枰宣面底色）
  - `grid`: `#5C4350`（温和梅墨棋格线）
  - `danger`: `#D94B6A`（技能锁定/危急警示胭脂红）
  - `ice`: `#77C4D4`（冰冻清霜青）
  - `growth`: `#79B88B`（黍耕耘嫩禾绿）
  - `black_light` / `black_dark`: `#546E6B` / `#192424`（青黛玄玉黑子）
  - `white_light` / `white_dark`: `#FFF9FB` / `#D4BAC6`（樱瓷脂玉白子）

### 1.2 字体角色令牌（`fonts`）
`ui_themes.py` 原生支持在 `theme.json` 中声明本地打包 `.ttf` 字体及缩放系数 `scale ∈ [0.85, 1.12]`：
```json
"fonts": {
  "event_title": { "file": "fonts/MaShanZheng-Regular.ttf", "families": "KaiTi,Microsoft YaHei UI", "scale": 1.05 },
  "seal":        { "file": "fonts/JFZSKSealScript_V3.5.ttf", "families": "KaiTi", "scale": 1.0 },
  "brush_wild":  { "file": "fonts/ZhiMangXing-Regular.ttf", "families": "KaiTi", "scale": 1.05 },
  "brush_poem":  { "file": "fonts/LongCang-Regular.ttf", "families": "KaiTi", "scale": 1.0 },
  "brush_cursive": { "file": "fonts/LiuJianMaoCao-Regular.ttf", "families": "KaiTi", "scale": 1.05 },
  "display":     { "file": "fonts/ZCOOLXiaoWei-Regular.ttf", "families": "SimSun,Microsoft YaHei UI", "scale": 1.0 },
  "body":        "Microsoft YaHei UI,Microsoft YaHei,SimHei",
  "number":      { "file": "fonts/ZCOOLXiaoWei-Regular.ttf", "families": "Consolas", "scale": 1.0 }
}
```
- **禁止项**：严禁使用系统自带生硬楷/隶/魏碑（`STLITI`/`STXINWEI`/`STXINGKA`）或缺失中文字符的 `Bahnschrift` 作为主标题/角色名。

---

## 2. Component Library（组件库与零生硬矢量红线）

项目采用**两层渲染解耦架构**：业务状态与事件逻辑完全停留在 [app.py](file:///E:/skill-based-gomoku/app.py) 与 [game_view.py](file:///E:/skill-based-gomoku/game_view.py)，视觉皮肤由 `UI`（[ui_widgets.py](file:///E:/skill-based-gomoku/ui_widgets.py)）、`JieyuanUI`（[event_ui.py](file:///E:/skill-based-gomoku/event_ui.py)）、`DreamcoreJieyuanUI`（[dreamcore_ui.py](file:///E:/skill-based-gomoku/dreamcore_ui.py)）与 `ThemedRenderer`（[themed_renderer.py](file:///E:/skill-based-gomoku/themed_renderer.py)）分别承担：

| 组件名称 | 代码落点 | 传统皮肤实现 | `dreamcore_jieyuan` 专属设计规范（严禁粗陋矢量画法） |
| :--- | :--- | :--- | :--- |
| **主菜单舞台** | `event_ui.menu` / `dreamcore_ui.menu` | 左侧纵列 4 个按钮框 | 全屏双月界园实景 + 中央 360° 绽放莲花与「岁陵」古篆 + 4 处亭台与挂牌 **1 对 1 联动高亮** |
| **主菜单/对局控制钮** | `settings_rect`, `pause_rect` | 切角纸板按钮 | **雕花瓷玉挂牌 / 官方玉钱令牌位图**，禁止纯黑现代胶囊或生硬纯色矩形 |
| **技能交互按钮** | `ThemedRenderer.draw_sidebar` / `dreamcore_ui` | 右栏 2 列灰色矩形 | 100% 高精细光栅贴图（水平瓷玉云纹符牌 / 竖式挂穗玉符 / 官方粉青八角花钱），含清晰数字印章与选中光晕 |
| **通用弹窗面板** | `UI.panel` → `event_style.paper` | 暗青切角框 | **AI 精绘樱粉曲角雕花瓷窗（`sui_garden_modal_frame`）** 或 **官方粉青八角山水明窗**，严禁纯矢量直线拼框 |
| **设置分页器** | `SettingsEditor`（[ui_widgets.py](file:///E:/skill-based-gomoku/ui_widgets.py)） | 每页 4 套皮肤，`<`/`>` 翻页 | 必须保持 5 套皮肤（`jade_lattice`、`original`、`wood`、`ink`、`dreamcore_jieyuan`）在 1/2 ↔ 2/2 页均可流畅切换且热预览 |
| **环境公告横幅** | `draw_environment_announcement` | 暗条 + 菱形 | 官方 `leave_notify_bg` 粉青水彩笔触长卷 + 柔光锚点 |
| **小品角色诗牌** | 对局界面（`dreamcore` 专属） | 右栏底部纯文字 | 紧凑型按岁家角色定制的雕花诗笺（夕-墨轴、重岳-砂金武匾、黍-翠玉稻纹、年-朱火印、望-云莲棋笺），绝不遮挡棋盘或角色面部 |

---

## 3. Frameworks & Libraries（框架与运行约束）

- **运行时**：Python 3.12 + Pygame 2.6.1（单进程桌面软件，60 FPS 主循环，`pygame.time.get_ticks()` 驱动所有非阻塞过渡动效如莲花绽放与亭台渐亮）。
- **离线美术管线**：Pillow (`PIL`) + NumPy（可选）用于透明通道抠图（纯 `#000000` 背景色度/亮度柔边抠底）、尺寸标准化与无头回归截图校验，**运行时仅依赖 Pygame 原生 Surface 加载与 `@lru_cache` 缓存**，不得引入重型运行时第三方 UI 库。
- **打包兼容**：所有路径必须通过 `constants.get_resource_path()` 或 `ui_themes._asset()`（基于 `THEME_ROOT` 相对解析，防路径逃逸），兼容 PyInstaller 单文件 `_MEIPASS`。

---

## 4. Asset Management（资产目录、清单与隔离规范）

### 4.1 皮肤目录隔离铁律
```text
assets/
  *.png                          # 根级公共角色立绘、*_background.png 大立绘、bg_*.png 关卡背景（只读复用）
  skins/
    jade_lattice/                # 旧界园皮肤 —— 严禁修改、覆盖或删除（回归强制校验 14 资产 SHA256 不变）
    wood/                        # 木色皮肤 —— 严禁修改
    ink/                         # 墨色皮肤 —— 严禁修改
    dreamcore_jieyuan/           # 本次独立重建的目标皮肤
      theme.json                 # 完整令牌、字体、13关角色与贴图清单
      fonts/                     # SIL OFL 开源毛笔与古篆字体（.ttf）
      generated/                 # AI 精绘并完成去底/裁切的原创位图（带完整 Alpha PNG）
      ui/                        # 经审核采选的官方界园 UI 精灵子集
```
- **溯源登记**：`docs/design/DREAMCORE_ASSET_MANIFEST.json` 必须登记每一张新增/复用素材的用途、最终 Prompt、生成方式、分辨率、透明通道状态、相对路径、SHA256 及来源范围（仅限本地游玩研究）。
- **缺素材安全回退**：任何缺失或损坏的皮肤资源在 `discover_themes()` 或 `GameView.select()` 中自动捕获并安全降级至内置 `original` 皮肤，保证零崩溃。

---

## 5. Icon & Sprite System（图标与光栅贴图提取标准）

1. **去底抠图规范**：AI 生成的纯 `#000000` 黑底高精细 UI 贴图（如 `sui_talisman_button_plate`、`dreamcore_talisman_plaque`、`sui_garden_modal_frame`），必须通过**边界洪泛填充（Flood-Fill）+ 边缘亮度柔化抗锯齿**转为真 32-bit RGBA PNG，严禁留黑边、严禁误挖主体内部暗色线条。
2. **官方精灵复用优先级**：优先复用 `E:\UI素材\界园\rglktp_rogue_5\` 与 `rglktp_rogue_5add\` 中官方已带真透明通道的精灵（`title_petal_front/back`、`rl5_topic_entry_lutos`、`entry_lutos_line`、`title_eye`、`drum_face`、`rlg5_copper_exchange_sel`、`leave_notify_bg`、`common_toast_bg`、`copper_back_nice_cloud_l/r`、`cloud_left/right`、`bg.png`、`img_bg_win.png`）。
3. **古篆与印章绘制**：使用 `JFZSKSealScript_V3.5.ttf` 动态渲染真实古篆字形并叠加微噪点宣纸纹理，替代硬编码低清图片。

---

## 6. Styling, Layout & Viewport Scaling（布局与多分辨率适配）

- **逻辑画布**：固定 `1280 × 720`（`WINDOW_SIZE`），所有组件与命中矩形（Hitbox）均定义在 `1280 × 720` 逻辑坐标系下。
- **自适应窗口**：[ui_viewport.py](file:///E:/skill-based-gomoku/ui_viewport.py) 中的 `WindowViewport` 负责在 `960×540`、`1280×720`、`1440×900` 等任意拉伸窗口下进行等比缩放（`smoothscale`）与指针坐标逆映射（`position()`），皮肤代码无需硬编码窗口 DPI 缩放。
- **棋盘坐标皮肤化路由**：
  - `jade_lattice` / `wood` / `ink` 继续严格使用 `BOARD_ORIGIN = (105, 88)`、`BOARD_RECT = Rect(69, 52, 633, 633)`、`HUD_RECT = Rect(735, 52, 476, 633)`，1 像素不动；
  - `dreamcore_jieyuan` 通过 `ThemedRenderer.board_origin()` / `board_rect()` 方法覆写为**居中玉枰对称双翼布局**（如 15×15 棋盘居中于画布黄金区，`get_pixel_from_cell`、`get_cell_from_pos`、`draw_board_flash`、`draw_stones`、`draw_win_line` 自动联动，点击落子与特效对齐 100% 精准）。

---

## 7. Project Structure & Figma-to-Pygame Workflow（工程结构与设计落地流程）

```text
E:\skill-based-gomoku\
  app.py                # 主状态机（MAIN_MENU / PLAYER_TURN / SKILL_SELECT / AI_TURN / OVERLAYS）
  game_view.py          # 皮肤路由代理、原版保底封装、网络弹窗
  themed_renderer.py    # 共享皮肤渲染基类（棋盘、棋子、侧栏、结算、暂停、公告）
  ui_themes.py          # 主题清单发现、校验、字体与色彩令牌加载
  ui_widgets.py         # 通用 UI 控件与分页 SettingsEditor
  ui_viewport.py        # 1280×720 逻辑画布与鼠标坐标缩放映射
  event_ui.py           # 旧界园（jade_lattice）专属组合渲染器（禁止改动破坏其外观）
  dreamcore_ui.py       # 界园梦核（dreamcore_jieyuan）专属全独立视觉与动效引擎
  docs/design/          # 设计研究板、岁家视觉圣经、Figma 规范、素材清单与视觉回归报告
```

### Figma → Pygame 标准同步流程
1. **在 Figma 中维护单一事实源**：建立 `Colors`、`Typography`、`Spacing/Rects` 变量集与 5 个核心 Frame（`1280×720`：`MainMenu`、`Match_DualWing`、`Settings_Modal`、`Result_Modal`、`Pause_Net_Modal`）。
2. **导出与校验令牌**：将颜色变量导出写入 `assets/skins/dreamcore_jieyuan/theme.json`（确认全部不透明 Hex），字体角色映射到 `assets/skins/dreamcore_jieyuan/fonts/`。
3. **切片与抠图**：将 Figma 中独立雕花按钮、窗框、印章以 `@2x` PNG 导出（或经黑底柔边抠图），登记入 `DREAMCORE_ASSET_MANIFEST.json`。
4. **代码实现与多分辨率视觉回归**：更新 `dreamcore_ui.py` 与 `themed_renderer.py` 的皮肤钩子，在 `SDL_VIDEODRIVER=dummy` 无头环境下截取全套 5 皮肤 × 核心界面 × 3 分辨率（`960×540` / `1280×720` / `1440×900`）截图并逐张目视审查，同步核验旧 `jade_lattice` 14 项资产 SHA256 与设置持久化、缺素材回退、核心五子棋/AI/快棋/联机逻辑。
