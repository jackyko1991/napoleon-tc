# Napoleon: Total War 繁體中文化 安裝／移除
# Adds two things and changes no game file:
#   <game>\data\napoleon_tc.pack
#   one line, mod "napoleon_tc.pack";, in %APPDATA%\The Creative Assembly\Napoleon\scripts\user.script.txt
[CmdletBinding()]
param(
    [string]$GameDir,
    [string]$ScriptDir = (Join-Path $env:APPDATA 'The Creative Assembly\Napoleon\scripts'),
    [switch]$Remove
)
$ErrorActionPreference = 'Stop'
$PackName = 'napoleon_tc.pack'
$ModLine = 'mod "' + $PackName + '";'
$OurLine = '^\s*mod\s+"?napoleon_tc\.pack"?\s*;?\s*$'

function Find-Game {
    $steam = @(
        (Get-ItemProperty 'HKCU:\Software\Valve\Steam' -ErrorAction SilentlyContinue).SteamPath
        (Get-ItemProperty 'HKLM:\SOFTWARE\WOW6432Node\Valve\Steam' -ErrorAction SilentlyContinue).InstallPath
    ) | Where-Object { $_ }
    foreach ($root in $steam) {
        $libraries = @($root)
        $vdf = Join-Path $root 'steamapps\libraryfolders.vdf'
        if (Test-Path -LiteralPath $vdf) {
            $found = [regex]::Matches([IO.File]::ReadAllText($vdf), '"path"\s+"([^"]+)"')
            $libraries += $found | ForEach-Object { $_.Groups[1].Value.Replace('\\', '\') }
        }
        foreach ($library in $libraries) {
            $dir = Join-Path $library 'steamapps\common\Napoleon Total War'
            if (Test-Path -LiteralPath (Join-Path $dir 'Napoleon.exe')) { return $dir }
        }
    }
}

# The game reads user.script.txt as UTF-16. Every other line in it is kept.
function Update-UserScript([bool]$add) {
    $path = Join-Path $ScriptDir 'user.script.txt'
    $lines = @()
    if (Test-Path -LiteralPath $path) {
        $lines = @([IO.File]::ReadAllLines($path, [Text.Encoding]::Default))
        $backup = "$path.napoleon_tc.bak"
        if (-not (Test-Path -LiteralPath $backup)) { Copy-Item -LiteralPath $path -Destination $backup }
    } elseif (-not $add) { return }
    $kept = @($lines | Where-Object { $_ -notmatch $OurLine })
    if ($add) { $kept += $ModLine }
    New-Item -ItemType Directory -Force -Path $ScriptDir | Out-Null
    [IO.File]::WriteAllLines($path, [string[]]$kept, [Text.Encoding]::Unicode)
}

try {
    if (-not $GameDir) { $GameDir = Find-Game }
    if (-not $GameDir) { $GameDir = (Read-Host '找不到遊戲，請輸入遊戲資料夾路徑 / Game folder').Trim('" ') }
    if (-not $GameDir -or -not (Test-Path -LiteralPath (Join-Path $GameDir 'Napoleon.exe'))) {
        throw "找不到 Napoleon.exe / Napoleon.exe not found: $GameDir"
    }
    if (Get-Process -Name 'Napoleon' -ErrorAction SilentlyContinue) {
        throw '請先關閉遊戲 / Close the game first'
    }
    $target = Join-Path (Join-Path $GameDir 'data') $PackName
    if ($Remove) {
        Update-UserScript $false
        if (Test-Path -LiteralPath $target) { Remove-Item -LiteralPath $target }
        Write-Host '已移除繁體中文化。 / Removed.'
    } else {
        Copy-Item -LiteralPath (Join-Path $PSScriptRoot $PackName) -Destination $target -Force
        Update-UserScript $true
        Write-Host "已安裝到 / Installed to: $target"
    }
    exit 0
} catch {
    Write-Host "失敗 / Failed: $($_.Exception.Message)" -ForegroundColor Red
    if ($_.Exception -is [UnauthorizedAccessException]) {
        Write-Host '請以系統管理員身分執行 / Run as administrator'
    }
    exit 1
}
