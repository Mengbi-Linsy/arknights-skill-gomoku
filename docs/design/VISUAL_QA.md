# 岁影弈 · 界园皮肤截图验收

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
