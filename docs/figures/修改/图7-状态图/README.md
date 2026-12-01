# 图 7 状态机图（视频级 + 阶段级 + 讲义修订）

- PD 定稿：图7-状态图-PD导出.png / .svg
- 模型：图7-状态图.oom
- 仓库完整版：图7-状态图.png / .svg
- 参考图：图7-状态机-参考图-三列.png、图7-状态机-带方框版.png、图7-状态机-无方框版.png

## 验收数

- 15 个状态；
- 21 条迁移（18 条业务迁移 + 3 条初始迁移）；
- 3 个 Start：视频、阶段、讲义各一个；
- V8 PENDING → FAILED 为虚线，表示服务重启兜底。

## 内容

- 视频级 VideoStatus：PENDING / RUNNING / SUCCEEDED / FAILED / PARTIAL；
- 阶段级 StageStatus：PENDING / RUNNING / DONE / PARTIAL / FAILED / SKIPPED；
- 讲义级 RevisionState：DRAFT / PENDING_CONFIRM / CONFIRMED / REVISED；
- 非法迁移不画箭头，统一 422；
- retry 不是自环：FAILED/PARTIAL 先回 PENDING，四阶段重置。

## 图注

图 7 状态机图：15 个状态 / 21 条迁移（含 3 条初始迁移）；视频级、阶段级、讲义级三台独立状态机。

## 用法

报告插图用 图7-状态图-PD导出.png；改图用 图7-状态图.oom。
仓库完整版 图7-状态图.png 可作对照，但以 PD 导出为准。