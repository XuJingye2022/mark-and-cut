<#
.SYNOPSIS
    为 Mark and Cut 生成快捷方式。

.EXAMPLE
    powershell -ExecutionPolicy Bypass -File scripts\install-shortcuts.ps1

.EXAMPLE
    powershell -ExecutionPolicy Bypass -File scripts\install-shortcuts.ps1 -Export -OutDir C:\Temp
#>
param(
    [string]$Name = "Mark and Cut",
    [ValidateSet("Desktop", "Startup")]
    [string]$Where = "Desktop",
    [string]$OutDir,
    [switch]$Export
)

$ErrorActionPreference = "Stop"

$repo = Split-Path -Parent $PSScriptRoot
$target = Join-Path $repo "scripts\export.bat"
if (-not $Export) {
    $target = Join-Path $repo "scripts\record.bat"
}
if (-not (Test-Path $target)) {
    throw "找不到启动脚本：$target"
}

if (-not $OutDir) {
    $OutDir = if ($Where -eq "Startup") {
        [Environment]::GetFolderPath("Startup")
    } else {
        [Environment]::GetFolderPath("Desktop")
    }
}
New-Item -ItemType Directory -Force -Path $OutDir | Out-Null

$label = if ($Export) { "导出" } else { "记录" }
$path = Join-Path $OutDir "$Name $label.lnk"

$shell = New-Object -ComObject WScript.Shell
$shortcut = $shell.CreateShortcut($path)
$shortcut.TargetPath = $target
$shortcut.WorkingDirectory = $repo
$shortcut.Description = "Mark and Cut $label"
$shortcut.WindowStyle = 1
$icon = Join-Path $repo ".venv\Scripts\python.exe"
if (Test-Path $icon) {
    $shortcut.IconLocation = "$icon,0"
}
$shortcut.Save()

Write-Output $path
