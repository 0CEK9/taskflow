param(
    [string]$Root = (Resolve-Path (Join-Path $PSScriptRoot '..')).Path
)

$ErrorActionPreference = 'Stop'
$contentPath = Join-Path $Root 'doc/presentation-content.json'
$deck = Get-Content $contentPath -Raw -Encoding utf8 | ConvertFrom-Json
if ($deck.slides.Count -ne 48) { throw "Expected 48 slides; found $($deck.slides.Count)." }
$duration = ($deck.slides | Measure-Object -Property minutes -Sum).Sum
if ($duration -lt 120) { throw "The slide timings total only $duration minutes." }

$pptPath = Join-Path $Root 'presentation.pptx'
$pdfPath = Join-Path $Root 'presentation.pdf'
$scriptPath = Join-Path $Root 'doc/presentation-script.md'
$diagramDir = Join-Path $Root 'doc'

function C([string]$Hex) {
    $h = $Hex.TrimStart('#')
    $r = [Convert]::ToInt32($h.Substring(0, 2), 16)
    $g = [Convert]::ToInt32($h.Substring(2, 2), 16)
    $b = [Convert]::ToInt32($h.Substring(4, 2), 16)
    return ($r + ($g * 256) + ($b * 65536))
}

$script:Color = @{
    Navy = C '#14213D'; Blue = C '#2864DC'; Teal = C '#16A6A1'; Gold = C '#E39B34'
    Ink = C '#17233D'; Muted = C '#62708A'; Paper = C '#F5F7FB'; White = C '#FFFFFF'
    PaleBlue = C '#EAF0FB'; PaleTeal = C '#E4F6F4'; Line = C '#DCE3EF'; Code = C '#101B30'
    PaleGold = C '#FFF3D9'; Green = C '#25866F'
}

function Add-Text($Slide, [string]$Text, [double]$X, [double]$Y, [double]$W, [double]$H,
                  [double]$Size = 18, [int]$Color = 0, [bool]$Bold = $false,
                  [string]$Font = 'Aptos', [int]$Align = 1) {
    $shape = $Slide.Shapes.AddTextbox(1, $X, $Y, $W, $H)
    $shape.Fill.Visible = 0
    $shape.Line.Visible = 0
    $tf = $shape.TextFrame
    $tf.WordWrap = -1
    $tf.AutoSize = 0
    $tf.MarginLeft = 0
    $tf.MarginRight = 0
    $tf.MarginTop = 0
    $tf.MarginBottom = 0
    $tf.TextRange.Text = $Text
    $tf.TextRange.Font.Name = $Font
    try { $tf.TextRange.Font.Size = $Size }
    catch { throw "Could not set font size $Size for text '$($Text.Substring(0, [Math]::Min(48, $Text.Length)))': $($_.Exception.Message)" }
    $tf.TextRange.Font.Color.RGB = $Color
    $tf.TextRange.Font.Bold = if ($Bold) { -1 } else { 0 }
    $tf.TextRange.ParagraphFormat.Alignment = $Align
    $tf.TextRange.ParagraphFormat.SpaceAfter = 6
    return $shape
}

function Add-Panel($Slide, [double]$X, [double]$Y, [double]$W, [double]$H,
                   [int]$Fill, [int]$Stroke = 0, [bool]$Round = $true) {
    $kind = if ($Round) { 5 } else { 1 }
    $shape = $Slide.Shapes.AddShape($kind, $X, $Y, $W, $H)
    $shape.Fill.Solid()
    $shape.Fill.ForeColor.RGB = $Fill
    if ($Stroke -eq 0) { $shape.Line.Visible = 0 }
    else { $shape.Line.ForeColor.RGB = $Stroke; $shape.Line.Weight = 1 }
    return $shape
}

function Add-Node($Slide, [string]$Text, [double]$X, [double]$Y, [double]$W, [double]$H,
                  [int]$Fill = 0, [double]$FontSize = 16) {
    $Text = $Text.Replace('\n', "`n")
    $shape = Add-Panel $Slide $X $Y $W $H $Fill $script:Color.Line $true
    $tf = $shape.TextFrame
    $tf.WordWrap = -1
    $tf.VerticalAnchor = 3
    $tf.MarginLeft = 8; $tf.MarginRight = 8; $tf.MarginTop = 4; $tf.MarginBottom = 4
    $tf.TextRange.Text = $Text
    $tf.TextRange.Font.Name = 'Aptos'
    $tf.TextRange.Font.Size = $FontSize
    $tf.TextRange.Font.Bold = -1
    $tf.TextRange.Font.Color.RGB = $script:Color.Navy
    $tf.TextRange.ParagraphFormat.Alignment = 2
    return $shape
}

function Add-Connector($Slide, [double]$X1, [double]$Y1, [double]$X2, [double]$Y2, [int]$Color) {
    $shape = $Slide.Shapes.AddConnector(1, $X1, $Y1, $X2, $Y2)
    $shape.Line.ForeColor.RGB = $Color
    $shape.Line.Weight = 1.5
    return $shape
}

function Add-Bullets($Slide, $Items, [double]$X = 64, [double]$Y = 155,
                     [double]$W = 830, [double]$H = 325, [double]$Size = 20) {
    if ($null -eq $Items -or $Items.Count -eq 0) { return }
    $text = ($Items | ForEach-Object { "•  $_" }) -join "`r"
    $shape = Add-Text $Slide $text $X $Y $W $H $Size $script:Color.Ink $false
    $shape.TextFrame.TextRange.ParagraphFormat.SpaceAfter = 13
    $shape.TextFrame.TextRange.ParagraphFormat.Bullet.Visible = 0
}

function Add-Header($Slide, $Item) {
    Add-Text $Slide $Item.section 50 22 860 20 10 $script:Color.Blue $true | Out-Null
    Add-Text $Slide $Item.title 50 48 860 60 30 $script:Color.Navy $true | Out-Null
    $bar = Add-Panel $Slide 50 119 50 4 $script:Color.Teal 0 $false
    Add-Text $Slide ('{0:00} / 48    •    {1} min' -f $Item.n, $Item.minutes) 755 512 155 18 9 $script:Color.Muted $false 'Aptos' 3 | Out-Null
}

function Add-CodeLayout($Slide, $Item) {
    Add-Panel $Slide 50 150 500 340 $script:Color.Code 0 $true | Out-Null
    $code = Add-Text $Slide $Item.code 68 169 464 302 14 $script:Color.White $false 'Consolas'
    $code.TextFrame.TextRange.ParagraphFormat.SpaceAfter = 0
    Add-Bullets $Slide $Item.body 590 165 320 318 17
}

function Add-TableLayout($Slide, $Item) {
    $rows = @($Item.rows)
    if ($rows.Count -eq 0) { return }
    if ($Item.columns) { $headers = @($Item.columns) }
    else { $headers = @($rows[0]); $rows = @($rows | Select-Object -Skip 1) }
    $allRows = [System.Collections.Generic.List[object]]::new()
    $allRows.Add([object]$headers)
    foreach ($row in $rows) { $allRows.Add([object]$row) }
    $left = 50; $top = 150; $width = 860
    $availableHeight = if ($Item.n -eq 14) { 250 } else { 292 }
    $rowHeight = [Math]::Min(52, [Math]::Floor($availableHeight / $allRows.Count))
    $colCount = $headers.Count
    $colWidths = switch ($colCount) {
        3 { @(160, 340, 360) }
        2 { @(340, 520) }
        default { @(for ($i = 0; $i -lt $colCount; $i++) { [Math]::Floor($width / $colCount) }) }
    }
    $y = $top
    for ($r = 0; $r -lt $allRows.Count; $r++) {
        $x = $left
        for ($c = 0; $c -lt $colCount; $c++) {
            $fill = if ($r -eq 0) { $script:Color.Navy } elseif ($c -eq 0) { $script:Color.PaleBlue } elseif (($r % 2) -eq 0) { $script:Color.White } else { $script:Color.Paper }
            $cell = Add-Panel $Slide $x $y $colWidths[$c] $rowHeight $fill $script:Color.Line $false
            $tf = $cell.TextFrame
            $tf.WordWrap = -1; $tf.VerticalAnchor = 3
            $tf.MarginLeft = 7; $tf.MarginRight = 7; $tf.MarginTop = 3; $tf.MarginBottom = 3
            $rowValues = $allRows[$r]
            $value = if ($c -lt $rowValues.Count) { [string]$rowValues[$c] } else { '' }
            $tf.TextRange.Text = $value
            $tf.TextRange.Font.Name = 'Aptos'
            $tf.TextRange.Font.Size = if ($r -eq 0) { 13 } else { 12 }
            $tf.TextRange.Font.Bold = if ($r -eq 0 -or $c -eq 0) { -1 } else { 0 }
            $tf.TextRange.Font.Color.RGB = if ($r -eq 0) { $script:Color.White } else { $script:Color.Ink }
            $tf.TextRange.ParagraphFormat.Alignment = 1
            $x += $colWidths[$c]
        }
        $y += $rowHeight
    }
    $noteY = [Math]::Min(459, $y + 9)
    Add-Bullets $Slide $Item.body 55 $noteY 850 ([Math]::Max(45, 490 - $noteY)) 14
}

function Add-DiagramLayout($Slide, $Item) {
    switch ($Item.n) {
        7 {
            $labels = @('Browser\nHTTP + JSON', 'Security\nidentity', 'Controller\nroute + DTO', 'Service + repo\nrules + query', 'PostgreSQL\nrows + keys')
            $xs = @(48, 225, 402, 579, 756)
            for ($i = 0; $i -lt $labels.Count; $i++) { Add-Node $Slide $labels[$i] $xs[$i] 190 150 110 $script:Color.PaleBlue 15 | Out-Null; if ($i -lt 4) { Add-Text $Slide '→' ($xs[$i] + 150) 226 27 35 24 $script:Color.Blue $true 'Aptos' 2 | Out-Null } }
            Add-Bullets $Slide $Item.body 68 340 820 130 18
        }
        15 {
            $labels = @('HTTP request', 'Controller', 'Service', 'Repository + JPA', 'PostgreSQL')
            $xs = @(48, 225, 402, 579, 756)
            for ($i = 0; $i -lt $labels.Count; $i++) { Add-Node $Slide $labels[$i] $xs[$i] 190 150 98 $script:Color.PaleTeal 15 | Out-Null; if ($i -lt 4) { Add-Text $Slide '→' ($xs[$i] + 150) 221 27 35 24 $script:Color.Blue $true 'Aptos' 2 | Out-Null } }
            Add-Bullets $Slide $Item.body 68 330 820 140 18
        }
        22 {
            $labels = @('Browser +\nSupabase JS', 'Auth +\nuser JWT', 'PostgREST\nresource API', 'PostgreSQL\nRLS + tables')
            $xs = @(76, 291, 506, 721)
            for ($i = 0; $i -lt $labels.Count; $i++) { Add-Node $Slide $labels[$i] $xs[$i] 190 160 110 $script:Color.PaleTeal 15 | Out-Null; if ($i -lt 3) { Add-Text $Slide '→' ($xs[$i] + 160) 226 50 35 24 $script:Color.Blue $true 'Aptos' 2 | Out-Null } }
            Add-Bullets $Slide $Item.body 68 340 820 130 18
        }
        27 {
            Add-Panel $Slide 50 150 420 300 $script:Color.White $script:Color.Line $true | Out-Null
            Add-Panel $Slide 490 150 420 300 $script:Color.White $script:Color.Line $true | Out-Null
            Add-Text $Slide 'CUSTOM SPRING PATH' 72 165 376 20 11 $script:Color.Blue $true | Out-Null
            Add-Text $Slide 'MANAGED BaaS PATH' 512 165 376 20 11 $script:Color.Teal $true | Out-Null
            $left = @('Browser UI', 'Spring REST API', 'Service + JPA', 'PostgreSQL')
            $right = @('Browser + client', 'Auth + PostgREST', 'PostgreSQL + RLS', 'Managed services')
            for ($i = 0; $i -lt 4; $i++) { Add-Node $Slide $left[$i] 94 (195 + $i * 55) 330 38 $script:Color.PaleBlue 14 | Out-Null; Add-Node $Slide $right[$i] 534 (195 + $i * 55) 330 38 $script:Color.PaleTeal 14 | Out-Null; if ($i -lt 3) { Add-Text $Slide '↓' 242 (230 + $i * 55) 35 20 15 $script:Color.Blue $true 'Aptos' 2 | Out-Null; Add-Text $Slide '↓' 682 (230 + $i * 55) 35 20 15 $script:Color.Teal $true 'Aptos' 2 | Out-Null } }
            Add-Bullets $Slide $Item.body 65 462 830 45 12
        }
        28 {
            Add-Node $Slide "USERS`nPK id`nemail · password_hash" 55 215 210 145 $script:Color.PaleBlue 15 | Out-Null
            Add-Node $Slide "CATEGORIES`nPK id · FK owner_id`nname · color" 365 165 225 135 $script:Color.PaleTeal 14 | Out-Null
            Add-Node $Slide "TASKS`nPK id · FK owner_id`nFK category_id`ntitle · status · priority`ndue_date · timestamps" 675 230 230 175 $script:Color.PaleGold 14 | Out-Null
            Add-Connector $Slide 265 245 365 232 $script:Color.Blue | Out-Null
            Add-Connector $Slide 265 330 675 330 $script:Color.Blue | Out-Null
            Add-Connector $Slide 590 232 675 300 $script:Color.Teal | Out-Null
            Add-Text $Slide '1  ─────  many' 259 195 113 24 12 $script:Color.Blue $true 'Aptos' 2 | Out-Null
            Add-Text $Slide '1  ─────  many' 265 330 125 24 12 $script:Color.Blue $true 'Aptos' 2 | Out-Null
            Add-Text $Slide '1  ─────  many' 588 278 97 24 12 $script:Color.Teal $true 'Aptos' 2 | Out-Null
            Add-Bullets $Slide $Item.body 62 435 840 70 13
        }
        30 {
            $labels = @('Browser\nno DB secret', 'Versioned API\nJSON contract', 'Spring service\nowner + rules', 'PostgreSQL\nprod profile')
            $xs = @(76, 291, 506, 721)
            for ($i = 0; $i -lt $labels.Count; $i++) { Add-Node $Slide $labels[$i] $xs[$i] 176 160 105 $script:Color.PaleBlue 14 | Out-Null; if ($i -lt 3) { Add-Text $Slide '→' ($xs[$i] + 160) 211 50 32 22 $script:Color.Blue $true 'Aptos' 2 | Out-Null } }
            Add-Panel $Slide 74 320 812 100 $script:Color.Navy 0 $true | Out-Null
            Add-Text $Slide 'HOST ENVIRONMENT: datasource URL  •  username  •  password  •  active profile' 98 344 765 52 16 $script:Color.White $true 'Aptos' 2 | Out-Null
            Add-Bullets $Slide $Item.body 66 432 825 72 13
        }
        43 {
            $labels = @('Provision DB\napply schema', 'Build image\nDockerfile', 'Set secrets\nprod profile', 'Health check\nservice ready', 'Smoke test\nregister + CRUD')
            $xs = @(48, 225, 402, 579, 756)
            for ($i = 0; $i -lt $labels.Count; $i++) { Add-Node $Slide $labels[$i] $xs[$i] 192 150 115 $script:Color.PaleBlue 14 | Out-Null; if ($i -lt 4) { Add-Text $Slide '→' ($xs[$i] + 150) 230 27 35 22 $script:Color.Blue $true 'Aptos' 2 | Out-Null } }
            Add-Bullets $Slide $Item.body 68 350 820 135 16
        }
        default { Add-Bullets $Slide $Item.body 64 155 830 325 20 }
    }
}

function Add-ScreenshotLayout($Slide, $Item) {
    $imagePath = Join-Path $Root $Item.image
    if (-not (Test-Path $imagePath)) { throw "Screenshot missing: $imagePath" }
    $Slide.Shapes.AddPicture($imagePath, 0, -1, 50, 145, 520, 390) | Out-Null
    Add-Panel $Slide 595 150 315 340 $script:Color.White $script:Color.Line $true | Out-Null
    Add-Bullets $Slide $Item.body 615 175 275 295 17
}

function Add-Cover($Slide, $Item) {
    $Slide.Background.Fill.ForeColor.RGB = $script:Color.Navy
    Add-Panel $Slide 0 0 14 540 $script:Color.Teal 0 $false | Out-Null
    Add-Text $Slide 'TEAM PROJECT IT  •  2026' 70 70 800 24 12 $script:Color.Teal $true | Out-Null
    Add-Text $Slide $Item.title 70 130 810 118 36 $script:Color.White $true | Out-Null
    Add-Text $Slide $Item.subtitle 72 270 800 54 23 $script:Color.PaleBlue $false | Out-Null
    Add-Text $Slide ($Item.body -join "`r") 72 390 800 90 16 $script:Color.White $false | Out-Null
    Add-Panel $Slide 72 362 92 4 $script:Color.Gold 0 $false | Out-Null
}

$powerPoint = $null
$presentation = $null
try {
    $powerPoint = New-Object -ComObject PowerPoint.Application
    $powerPoint.Visible = -1
    $powerPoint.WindowState = 2
    $presentation = $powerPoint.Presentations.Add(-1)
    $presentation.PageSetup.SlideSize = 16
    $presentation.PageSetup.SlideWidth = 960
    $presentation.PageSetup.SlideHeight = 540
    $scriptLines = [System.Collections.Generic.List[string]]::new()
    $scriptLines.Add('# TaskFlow presentation script')
    $scriptLines.Add('')
    $scriptLines.Add("Target recording length: **$duration minutes** (48 slides). Use the speaker notes for full narration and the timed demonstration cues.")
    $scriptLines.Add('')

    foreach ($item in $deck.slides) {
        Write-Output "Building slide $($item.n): $($item.title)"
        $slide = $presentation.Slides.Add([int]$item.n, 12)
        $slide.FollowMasterBackground = $false
        $slide.Background.Fill.Solid()
        $slide.Background.Fill.ForeColor.RGB = $script:Color.Paper

        if ($item.layout -eq 'cover') { Add-Cover $slide $item }
        else {
            Add-Header $slide $item
            switch ($item.layout) {
                'code' { Add-CodeLayout $slide $item }
                'diagram' { Add-DiagramLayout $slide $item }
                'table' { Add-TableLayout $slide $item }
                'screenshot' { Add-ScreenshotLayout $slide $item }
                'references' { Add-Bullets $slide $item.body 62 150 830 340 16 }
                default { Add-Bullets $slide $item.body 64 155 830 325 20 }
            }
        }

        $noteText = "Target delivery time: $($item.minutes) minutes.`r`n`r`n$($item.notes)"
        try {
            $notesBody = $slide.NotesPage.Shapes.Placeholders(2)
            $notesBody.TextFrame.TextRange.Text = $noteText
        } catch {
            throw "Could not write speaker notes for slide $($item.n): $($_.Exception.Message)"
        }
        $scriptLines.Add("## Slide $($item.n): $($item.title) ($($item.minutes) min)")
        $scriptLines.Add('')
        $scriptLines.Add($item.notes)
        $scriptLines.Add('')
    }

    $presentation.SaveAs($pptPath, 24)
    $presentation.SaveAs($pdfPath, 32)
    $presentation.Slides.Item(27).Export((Join-Path $diagramDir 'architecture.png'), 'PNG', 1600, 900)
    $presentation.Slides.Item(28).Export((Join-Path $diagramDir 'database-schema.png'), 'PNG', 1600, 900)
    Set-Content -Path $scriptPath -Value ($scriptLines -join "`r`n") -Encoding utf8
    $presentation.Close()
    $presentation = $null
    $powerPoint.Quit()
    $powerPoint = $null
    Write-Output "Built 48-slide deck ($duration minutes): presentation.pptx, presentation.pdf, doc/presentation-script.md"
} finally {
    if ($presentation -ne $null) { try { $presentation.Close() } catch {} }
    if ($powerPoint -ne $null) { try { $powerPoint.Quit() } catch {} }
}

