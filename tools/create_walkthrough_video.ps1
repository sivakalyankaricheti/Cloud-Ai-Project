$ErrorActionPreference = 'Stop'
$root = (Resolve-Path (Join-Path $PSScriptRoot '..')).Path
$transcriptPath = Join-Path $root 'docs\video_narration.txt'
$deckPath = Join-Path $root 'docs\Event_Driven_ML_Pipeline_Presentation.pptx'
$videoPath = Join-Path $root 'docs\Event_Driven_ML_Pipeline_Walkthrough.mp4'
$audioDir = Join-Path $root '.build\video_audio'
New-Item -ItemType Directory -Force -Path $audioDir | Out-Null

$raw = Get-Content -Raw -LiteralPath $transcriptPath
$sections = @()
$current = ''
foreach ($line in ($raw -split "`r?`n")) {
    if ($line -match '^\d\d:\d\d–\d\d:\d\d \| ') {
        if ($current.Trim()) { $sections += $current.Trim() }
        $current = ''
    } elseif ($line -notmatch '^Five-minute project walkthrough narration$') {
        $current += ' ' + $line.Trim()
    }
}
if ($current.Trim()) { $sections += $current.Trim() }
if ($sections.Count -ne 12) { throw "Expected 12 narration sections, found $($sections.Count)." }

Add-Type -AssemblyName System.Speech
$synth = New-Object System.Speech.Synthesis.SpeechSynthesizer
$synth.Rate = 1
$audioFiles = @()
$durations = @()
for ($i = 0; $i -lt $sections.Count; $i++) {
    $audio = Join-Path $audioDir ('slide-{0:D2}.wav' -f ($i + 1))
    $synth.SetOutputToWaveFile($audio)
    $synth.Speak($sections[$i].Trim())
    $synth.SetOutputToNull()
    $bytes = [System.IO.File]::ReadAllBytes($audio)
    $byteRate = [BitConverter]::ToInt32($bytes, 28)
    $dataLength = [BitConverter]::ToInt32($bytes, 42)
    if ($byteRate -le 0) { throw "Could not read audio duration from $audio" }
    $audioFiles += $audio
    $durations += ($dataLength / $byteRate)
}
$synth.Dispose()

$minTimes = @($durations | ForEach-Object { $_ + 1.2 })
$minTotal = ($minTimes | Measure-Object -Sum).Sum
if ($minTotal -gt 300) { throw "Narration needs $([math]::Round($minTotal,1)) seconds. Shorten narration before exporting a five-minute video." }
$padding = (300 - $minTotal) / 12

$ppt = New-Object -ComObject PowerPoint.Application
$ppt.Visible = -1
$ppt.WindowState = 2
$presentation = $ppt.Presentations.Open($deckPath, $false, $false, $false)
if ($presentation.Slides.Count -ne 12) { throw "Expected a 12-slide deck, found $($presentation.Slides.Count)." }
for ($i = 1; $i -le 12; $i++) {
    $slide = $presentation.Slides.Item($i)
    $audioShape = $slide.Shapes.AddMediaObject2($audioFiles[$i - 1], $false, $true, 8, 8, 16, 16)
    $audioShape.Name = "Narration $i"
    $audioShape.AnimationSettings.PlaySettings.PlayOnEntry = $true
    $audioShape.AnimationSettings.PlaySettings.HideWhileNotPlaying = $true
    $audioShape.AnimationSettings.PlaySettings.LoopUntilStopped = $false
    $transition = $slide.SlideShowTransition
    $transition.AdvanceOnClick = $false
    $transition.AdvanceOnTime = $true
    $transition.AdvanceTime = [single]($minTimes[$i - 1] + $padding)
}
$presentation.SlideShowSettings.AdvanceMode = 2
if (Test-Path -LiteralPath $videoPath) { Remove-Item -LiteralPath $videoPath -Force }
$presentation.CreateVideo($videoPath, $true, 5, 720, 30, 85)
$deadline = (Get-Date).AddMinutes(12)
do {
    $status = $presentation.CreateVideoStatus
    if ($status -in 1, 2) { Start-Sleep -Seconds 2 }
} while ($status -in 1, 2 -and (Get-Date) -lt $deadline)
$presentation.Close()
$ppt.Quit()
[void][System.Runtime.InteropServices.Marshal]::ReleaseComObject($presentation)
[void][System.Runtime.InteropServices.Marshal]::ReleaseComObject($ppt)
if ($status -ne 3 -or -not (Test-Path -LiteralPath $videoPath)) { throw "PowerPoint video export failed with status $status." }
$file = Get-Item -LiteralPath $videoPath
[pscustomobject]@{
    Video = $file.FullName
    Bytes = $file.Length
    TargetDurationSeconds = 300
    NarrationSeconds = [math]::Round(($durations | Measure-Object -Sum).Sum, 1)
    Voice = 'Windows text to speech'
} | ConvertTo-Json | Set-Content -LiteralPath (Join-Path $root 'docs\video_export_details.json') -Encoding UTF8
Get-Content -Raw -LiteralPath (Join-Path $root 'docs\video_export_details.json')
