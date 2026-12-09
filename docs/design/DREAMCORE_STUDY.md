# 岁影弈 · 界园梦核（绿粉幻境）皮肤设计说明

更新时间：2026-12-07

## 1. 定位与皮肤库位置

- **`skin_id`**：`dreamcore_jieyuan`（独立目录 `assets/skins/dreamcore_jieyuan/`）
- **显示名 / 副标题**：`界园梦核` / `绿粉幻境`
- **排序**：`order: 50`（作为第 5 套皮肤排入设置面板皮肤分页第 2 页 `2 / 2`，前 4 套 `jade_lattice`、`original`、`wood`、`ink` 的名称、排序、素材目录和视觉完全保留）
- **UI 适配架构**：新增独立 `dreamcore_ui.py`（`DreamcoreJieyuanUI`），通过 `theme.json` 中的 `"ui_style": "dreamcore"` 路由，与旧界园 `JieyuanUI` 完全解耦。

## 2. 视觉方向：中式梦核（绿—粉红界园）

参考来源：
- 官方专题与风格审计：`https://ak.hypergryph.com/is/gardenofgrotesqueries`、`docs/design/JIEYUAN_STUDY.md`、`artifacts/design/jieyuan_figma_study.png`
- 本地界园原始素材：`E:\UI素材\界园\bg_zone_4.png`、`bg_zone_5.png`、`bg_zone_6.png`、`4dccb20466cbb015042a72409a84147a1792593725.jpg`、`6f922f7314ec304904dc000fa888fa831792593725.jpg` 及 `rglktp_rogue_5add\`（`img_bkg.png`、`bg_flow.png`、`copper_frame_low.png`、`detail_selecting_frame.png`、`bg_grain.png` 等）
- 网络资料检索：明日方舟《岁的界园志异》“中式梦核（Chinese Dreamcore）”美学核心——幽邃松青底色与高辨识桃粉/品红的互补碰撞、色散双边错位（chromatic aberration）、点彩印刷颗粒（risograph grain）与阈限园林倒影。

提炼的 6 条执行规范：
1. **双极色阶系统**：以深松青漆底（`#0c1718` / `#132425`）确保高可读性，叠加荧光玉青边框（`#63ecc9` / `#72f2d2`）与梦核桃粉焦点（`#ff6fa3` / `#f7b3cc`），正文使用淡瓷粉白（`#fff4f7`）。
2. **全幅梦核全景主菜单**：摒弃旧界园“左栏+右框分屏”，改用原创全幅 16:9 绿粉梦核园林全景（右侧玉青八角亭、月门、点彩粉太湖石与水雾莲灯，左侧平滑渐变入深松青暗雾区），搭配右上角切角志异铭牌。
3. **色散标题与思源宋体字阶**：主标题及弹窗主标题采用 `Noto Serif SC`（区别于旧界园 `KaiTi`），施加 ±2px 青/粉微透明色散投影，并辅以竖排「界/园」双色印章。
4. **粉青双切角票券控件**：模式卡与功能按钮采用切角深松青底板 + 左侧玉青/桃粉竖条指示 + 悬停 140ms 绿粉微光扫过；主操作按钮（应用、继续游戏、连接）采用深梅粉渐变底与桃粉高光边框。
5. **瓷青粉雾棋盘与高对比棋子**：棋盘使用原创 1:1 淡天青宣纸釉面（中心清浅保证 15×15 线格与黑白子高对比，四角透出轻柔桃粉梦雾），搭配松墨黑子与珠光粉白子、桃粉最后落子标记与五连高亮。
6. **角色云纹光环统一**：沿用已校准的 13 关角色裁切与专属背景，将人物后层圆纹替换为界园原素材 `copper_frame_low.png`（青粉祥云光环）。

## 3. 与现有四套皮肤的差异对照

| 皮肤 | `skin_id` | 主视觉特征 | 字体主阶 | UI 渲染路径 |
| --- | --- | --- | --- | --- |
| 旧界园 | `jade_lattice` | 深墨青低饱和单色系、暖灰金边、左右分栏主菜单 | `KaiTi` | `JieyuanUI`（保持不变） |
| **界园梦核（新增）** | **`dreamcore_jieyuan`** | **幽松青 × 桃粉中式梦核、全幅全景、青粉色散标题、瓷青粉雾棋盘** | **`Noto Serif SC`** | **`DreamcoreJieyuanUI`** |
| 旧皮肤 | `original` | 经典 860×660 原版保底画布 | 系统黑体 | `GameRenderer`（不依赖 skins） |
| 木色 | `wood` | 暖木暖光棋盘与传统框架 | `KaiTi` | `ThemedRenderer` |
| 墨色 | `ink` | 冷墨留白水墨笔触 | `SimSun` | `ThemedRenderer` |

## 4. 素材来源、原创生成与授权边界

完整路径、尺寸、透明通道、最终 Prompt 与 SHA256 见 [DREAMCORE_ASSET_MANIFEST.json](DREAMCORE_ASSET_MANIFEST.json)：
- **原创生成位图（3 张，内置 `image-generator` / `image_gen` 生成并落盘 `assets/skins/dreamcore_jieyuan/generated/`）**：
  - `generated/menu_hero.png`（1376×768，不透明）：主菜单绿粉中式梦核园林全景。
  - `generated/board_surface.png`（1024×1024，不透明）：淡瓷青中心 + 外缘桃粉薄雾 15×15 棋盘底面。
  - `generated/panel_veil.png`（1376×768，不透明）：深松青暗漆 + 幽暗飞檐与对角粉雾面板衬底。
- **本地界园原始 UI 素材（复制至 `assets/skins/dreamcore_jieyuan/ui/`，未改动 `jade_lattice`）**：来自 `E:\UI素材\界园\` 与 `E:\UI素材\界园\rglktp_rogue_5add\`。
- **授权范围**：沿用既有约定，仅限**本地试玩**；包含用户提供的明日方舟相关美术素材与风格参考，不声明可公开商用。
