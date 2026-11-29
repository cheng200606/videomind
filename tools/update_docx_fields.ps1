# 交付文档 Word 后处理：SVG 矢量图原生嵌入 + 全域更新（目录/图表目录/题注 SEQ/页码）。
#
# 用法（仓库根目录）：
#   powershell -NoProfile -ExecutionPolicy Bypass -File tools/update_docx_fields.ps1
#
# 处理对象：docs/delivery/VideoMind_交付文档_v0.17.docx（由 tools/fill_delivery_docx.py 生成）
# 步骤：
#   1. 找到所有「〔SVGEMBED:路径〕」标记段，整段替换为 Word 原生内嵌 SVG
#      （Word 2016+ 自动生成栅格回退，宽度压到 15cm、等比锁定、居中）；
#   2. 更新全部故事流的域（题注 SEQ、页脚 PAGE 等）；
#   3. 更新目录与图表目录（TOC \o / TOC \c），重新分页后再刷一遍保证页码正确；
#   4. 保存并退出。
# 注意：本文件必须保存为 UTF-8 **带 BOM**（Windows PowerShell 5.1 按 ANSI 读无 BOM 的脚本，
#       中文注释与中文文件名会读坏）。退出码：0 成功；2 Word 或文档不可用。

$ErrorActionPreference = "Stop"

$root = Split-Path -Parent (Split-Path -Parent $MyInvocation.MyCommand.Path)
$docPath = Join-Path $root "docs\delivery\VideoMind_交付文档_v0.17.docx"

if (-not (Test-Path $docPath)) {
    Write-Output "[FAIL] doc not found: $docPath"
    exit 2
}

$word = New-Object -ComObject Word.Application
$word.Visible = $false
$word.DisplayAlerts = 0   # wdAlertsNone

$doc = $null
try {
    $doc = $word.Documents.Open($docPath, $false, $false)

    # ---- 1) SVGEMBED 标记 → 原生 SVG 内嵌图 ----
    $embedded = 0
    $failed = 0
    for ($i = 0; $i -lt 20; $i++) {
        $rng = $doc.Content
        $find = $rng.Find
        $find.ClearFormatting()
        $find.Forward = $true
        $find.Wrap = 0        # wdFindStop
        $hit = $find.Execute("SVGEMBED:")
        if (-not $hit) { break }

        $para = $rng.Paragraphs(1)
        $paraText = $para.Range.Text
        $rel = ""
        if ($paraText -match "SVGEMBED:(\S+)") { $rel = $Matches[1].Trim() }
        # 截掉随 \S+ 捕进来的收尾全角括号等非路径字符
        $rel = $rel -replace "[^A-Za-z0-9_./\-]+$", ""
        if ($rel -eq "") {
            $rng.Text = "SVGEMBED-DONE-NOPATH"
            continue
        }

        $abs = Join-Path $root ($rel -replace "/", "\")
        if (-not (Test-Path $abs)) {
            Write-Output "[WARN] svg missing, marker kept: $rel"
            $rng.Text = "SVGEMBED-DONE-MISSING"
            $failed++
            continue
        }

        $rng2 = $para.Range.Duplicate
        $rng2.End = $rng2.End - 1        # 排除段落标记
        $origText = $rng2.Text
        $rng2.Text = ""
        try {
            $shape = $rng2.InlineShapes.AddPicture($abs, $false, $true, $rng2)
            $shape.LockAspectRatio = -1      # msoTrue
            if ($shape.Width -gt 425.2) { $shape.Width = 425.2 }   # 15cm = 425.2pt
            $rng2.Paragraphs(1).Format.Alignment = 1               # wdAlignParagraphCenter
            $embedded++
        } catch {
            Write-Output ("[WARN] svg insert failed ({0}): {1}" -f $rel, $_.Exception.Message)
            $rng2.Text = $origText -replace "SVGEMBED:", "SVGEMBED-DONE-FAIL:"
            $failed++
        }
    }

    # ---- 2) 全故事流域更新（SEQ 题注 / 页脚 PAGE 等）----
    $story = $doc.StoryRanges
    while ($null -ne $story) {
        if ($null -ne $story.Fields) {
            try { $story.Fields.Update() | Out-Null } catch { }
        }
        $story = $story.NextStoryRange
    }

    # ---- 3) 目录与图表目录：更新 → 重分页 → 再更新（页码收敛）----
    # Word 的 TablesOfContents 集合对 TOC \c（图表目录）不一定收录，逐域兜底更新
    foreach ($toc in @($doc.TablesOfContents)) { try { $toc.Update() | Out-Null } catch { } }
    foreach ($f in $doc.Fields) {
        $code = $f.Code.Text
        if ($code.TrimStart().StartsWith("TOC") -and $code.IndexOf("\c", [System.StringComparison]::Ordinal) -ge 0) {
            try { $null = $f.Update() } catch { }
        }
    }
    $doc.Repaginate() | Out-Null
    $story = $doc.StoryRanges
    while ($null -ne $story) {
        if ($null -ne $story.Fields) {
            try { $story.Fields.Update() | Out-Null } catch { }
        }
        $story = $story.NextStoryRange
    }
    foreach ($toc in @($doc.TablesOfContents)) { try { $toc.Update() | Out-Null } catch { } }
    foreach ($f in $doc.Fields) {
        $code = $f.Code.Text
        if ($code.TrimStart().StartsWith("TOC") -and $code.IndexOf("\c", [System.StringComparison]::Ordinal) -ge 0) {
            try { $null = $f.Update() } catch { }
        }
    }

    $doc.Save()

    $leftOver = 0
    $scan = $doc.Content
    $scan.Find.ClearFormatting()
    if ($scan.Find.Execute("SVGEMBED:")) { $leftOver = 1 }
    Write-Output ("[OK] svg embedded={0} failed={1} leftover={2} tocs={3}" -f $embedded, $failed, $leftOver, $doc.TablesOfContents.Count)
    $doc.Close($false)
    $doc = $null
}
finally {
    if ($null -ne $doc) { $doc.Close($false) }
    $word.Quit()
    [System.Runtime.InteropServices.Marshal]::ReleaseComObject($word) | Out-Null
}

exit 0
