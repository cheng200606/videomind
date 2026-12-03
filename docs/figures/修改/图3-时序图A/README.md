# 图 3 时序图 A（按设计文档改）

- 定稿插图：图3-时序图A-PD导出.png / .svg（PowerDesigner 16.5 从 图3-时序图A.oom 直接导出）
- 模型：图3-时序图A.oom（11 条消息 + F1–F4 片段 + 3 条注释）

## 内容

11 条消息：

1. POST /api/batches（files×N）
2. ParseMutex.claim(batch)
3. true / false（返回）
4. 201 {id, video_count, rejected}（返回）
5. GET /progress（订阅 SSE）
6. asr.transcribe / ocr.recognize
7. AsrResult + FrameText（返回）
8. llm.structure（分块）
9. draft + report（返回）
10. INSERT 证据/条目/产物/版本
11. emit 阶段事件（SSE）

## 片段（对应设计文档表 2-5）

- F1 alt，消息 2–4：[claim 返回 false] → 409 / [else：claim 成功]
- F2 loop，消息 6–11：[每条视频，按 id 顺序，不并发]；消息 5（订阅进度）在 loop 外
- F3 alt，消息 6：[无关键帧/OCR 未启用] / [else]
- F4 alt，消息 8–9：[failed_chunks 非空] / [else：全部成功]

返回消息：3/4/7/9，虚线 + 开放箭头。409 只在 F1 的 false 分支用文字标注，不单独占一条返回消息。

三个 alt 在图上都显示两个条件，并用虚线画出区域分隔：F1 第二条件是 [else：claim 成功]，F3 是 [else]，F4 是 [else：全部成功]。

## 说明

交付文档插图即 PD 原生导出：消息写“中文动作（英文接口/方法）”，例如“提交批次（POST /api/batches）”“抢批次锁（ParseMutex.claim）”，既适合课程图阅读，又能和代码对上。
模型 .oom 已同步为 11 条消息和 F1–F4 分区框；重新导出时按需微调消息高度和片段框即可。

> ref 局部细化的画法（Toolbox → Interaction Reference，Referenced diagram 指向“图3-附1 阶段③ 分块结构化”，双击 ref 框打开子图）保留备查，本目录不再单独存示意图。

## PD 原生导出（含激活条）

- 图3-时序图A-PD导出.png / .svg：从 图3-时序图A.oom 直接导出。
- 内容：5 条生命线、11 条主消息 + 409 分支、F1–F4、激活条。
- 409 已放在 F1 的 false 分支，消息 3 下面、else 分隔线上面。
- 激活条：前端 1–4、接口层 2–4（含 409 与 201）、管线 3–11、引擎 6–7 / 8–9、存储 10；2026-12-01 01:52 最终复核。
- 本图即交付文档图 4-4；PD 原生导出字号偏小，文档里按 15 cm 宽排版。

## 对应文档

- 设计文档 2.4 已改为“返回消息 3、4、7、9”，并补充 F1–F4 与表 2-5 的对应说明。
- 因原 docx 正在 WPS 中打开，更新版另存为：
  - 03-顺序图-设计文档-更新版.docx
  - PDF/03-顺序图-设计文档-更新版.pdf
