<#
.SYNOPSIS
    Cleanup script for Antigravity temporary files.
.DESCRIPTION
    Analyzes and removes old browser recordings, scratch files, and logs from the Antigravity data directory.
.PARAMETER DaysToKeep
    Number of days of data to retain. Default is 30.
.PARAMETER AnalyzeOnly
    Only show disk usage without deleting anything.
.PARAMETER Quiet
    Suppress confirmation prompts.
#>
param(
    [int]$DaysToKeep = 30,
    [switch]$AnalyzeOnly,
    [switch]$Quiet
)

$AntigravityPath = "C:\Users\yadhu\.gemini\antigravity"
$Targets = @(
    "browser_recordings",
    "scratch",
    "playground",
    "brain"
)

Write-Host "--- Antigravity Maintenance Tool ---" -ForegroundColor Cyan

if (-not (Test-Path $AntigravityPath)) {
    Write-Error "Could not find Antigravity path: $AntigravityPath"
    return
}

# 1. Analyze Usage
Write-Host "Analyzing disk usage..."
foreach ($target in $Targets) {
    $path = Join-Path $AntigravityPath $target
    if (Test-Path $path) {
        $files = Get-ChildItem -Path $path -Recurse -File -ErrorAction SilentlyContinue
        if ($files) {
            $size = ($files | Measure-Object -Property Length -Sum).Sum / 1GB
            $count = $files.Count
            Write-Host ("{0,-20} : {1,8:N2} GB ({2} files)" -f $target, $size, $count)
        } else {
            Write-Host ("{0,-20} :     0.00 GB (0 files)" -f $target)
        }
    }
}

if ($AnalyzeOnly) {
    Write-Host "`nAnalysis complete. No files were deleted." -ForegroundColor Green
    return
}

# 2. Cleanup Logic
$CutoffDate = (Get-Date).AddDays(-$DaysToKeep)
Write-Host "`nCleaning up files older than $($CutoffDate.ToShortDateString())..." -ForegroundColor Yellow

# Browser Recordings
$RecPath = Join-Path $AntigravityPath "browser_recordings"
if (Test-Path $RecPath) {
    $OldRecs = Get-ChildItem -Path $RecPath -Recurse -File | Where-Object { $_.LastWriteTime -lt $CutoffDate }
    if ($OldRecs) {
        Write-Host "Removing $($OldRecs.Count) old recordings..."
        $OldRecs | Remove-Item -Force
    }
}

# Scratch & Playground (Entirely temporary)
foreach ($dir in "scratch", "playground") {
    $path = Join-Path $AntigravityPath $dir
    if (Test-Path $path) {
        $items = Get-ChildItem -Path $path -Recurse
        if ($items) {
            Write-Host "Clearing $dir..."
            $items | Remove-Item -Recurse -Force -ErrorAction SilentlyContinue
        }
    }
}

Write-Host "`nCleanup finished successfully." -ForegroundColor Green
