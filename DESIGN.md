---
version: alpha
name: 岁影弈·界园主题
description: 技能五子棋的墨青界园主题，使用围合的场景、切角框和角色分层
colors:
  primary: "#8BBBAC"
  stage: "#18201E"
  panel: "#283633"
  text: "#EDE9D9"
  muted: "#B7BBAD"
  trim: "#A39B77"
  line: "#657F71"
  board: "#BECDC3"
  grid: "#425449"
  danger: "#E7AB94"
typography:
  title:
    fontFamily: KaiTi
    fontSize: 82px
  action:
    fontFamily: Microsoft YaHei UI
    fontSize: 22px
  note:
    fontFamily: Microsoft YaHei UI
    fontSize: 17px
  counter:
    fontFamily: Bahnschrift
    fontSize: 20px
spacing:
  mode-gap: 10px
components:
  mode-button:
    width: 314px
    height: 64px
    typography: "{typography.action}"
    textColor: "{colors.text}"
    backgroundColor: "{colors.panel}"
  selection-light:
    width: 259px
    height: 74px
    backgroundColor: "{colors.primary}"
  board:
    backgroundColor: "{colors.board}"
    textColor: "{colors.grid}"
  stage:
    backgroundColor: "{colors.stage}"
  paper-panel:
    backgroundColor: "{colors.panel}"
    textColor: "{colors.text}"
  auxiliary:
    textColor: "{colors.muted}"
  frame:
    backgroundColor: "{colors.trim}"
  level-notice:
    textColor: "{colors.danger}"
  slider-track:
    backgroundColor: "{colors.line}"
omitted:
  - rounded
---

## Overview

《岁影弈》是岁家主题的技能五子棋。界园主题用墨青框、山形纹理和暖色细线连接菜单、棋盘与弹窗。

## Colors

墨青是界面底色，浅色文字负责阅读。青绿用于选中反馈。各角色的原背景保留自身色温，文字所在区域叠一层深色以保证对比。

## Typography

楷体用于屏幕主标题，沿用工程里的微软雅黑 UI 排正文和操作，计数沿用工程字体。活动题字作为字阶参照，画面显示本游戏的标题和命令。

## Layout

主菜单将模式纵向放在左侧，右侧展示亭与松树。棋盘为对局的主要操作面，命令、计时与角色信息位于侧栏。结算延续文字与人物区分列。

## Elevation & Depth

弹窗用暗底山纹和角落帘纹，明暗以薄层叠加。对局和结算的人物区分为关卡背景、淡化的完整立绘和上身肖像。环纹放在人物背后。

## Shapes

按钮保留素材自带的切角。八角选择框按原宽高比绘制。控件位置和大小适配本游戏文字和操作范围。

## Components

菜单用切角轮廓。其它动作保留细纹底板，按墨青配色调整明暗。青绿树影作为悬停反馈。关闭按钮使用透明斜叉图，选项框使用已有八角状态图。

## Do's and Don'ts

使用本地已确认资产与现有工程字体。缺少对应资源的组件沿用现有功能，记录差距。禁止加入自制替代贴图、外部字体包和无依据的装饰。
