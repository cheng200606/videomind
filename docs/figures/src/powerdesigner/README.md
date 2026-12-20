# PowerDesigner 源文件（图 5 / 图 6 / 图 8）

本目录是 C 线 2026-12-04 用 PowerDesigner 重做的源文件：

| 文件 | 内容 |
| --- | --- |
| `fig5-class.oom` | 图 5 类图 + 图 8 部署图（同一个 OOM 的两个 diagram） |
| `fig6-er.pdm` | 图 6 PDM（11 表 / 10 外键 / 索引） |

对应导出物：

- `docs/figures/svg/fig5-class.svg`
- `docs/figures/svg/fig6-er.svg`
- `docs/figures/svg/fig8-deployment.svg`

## 版本与口径

- PowerDesigner **16.5 Trial**（原制作机只有 16.5 安装包；不是 16.7）。
- PDM 的 DBMS 是 **MySQL 5.0**（16.5 无 SQLite 定义）；PDM 只作结构图与可维护源，不用于生成 SQLite DDL；数据字典仍以 SQLite 口径为准。
- SVG 由 PD 导出 EMF，再经 Inkscape 转 SVG（16.5 自动化接口不支持 SVG 直出）；文字仍是文本，图形是矢量。
- 图 5 的组合/聚合菱形通过连线 `ArrowStyle` 绘制（8×实心、1×空心）；`.oom` 的 `Association.Aggregation` 属性仍为 False，只看图不受影响，维护模型时可在 GUI 右键补语义。
- 图 8 的 6 条连接已画出；其中 `spawn + /api/health` 有一条走线被符号遮挡，导出图里只看到较短一截。artifact 清单中以 `SQLite（videomind.db）` 明示数据库。
- 2x PNG 没有入库：交付包里的 `@2x` 是 1x 位图放大，不是矢量重渲染；Word 如需位图，用外部交付包。

## 注意

- **不要运行** `docs/figures/src/fig5-class.py`：它是旧图 5 的手工布局脚本，会覆盖本目录对应的新 SVG。
- 旧图的 `.puml` 仍保留在 `src/` 作为历史源；新的官方源以本目录的 `.oom` / `.pdm` 为准。
