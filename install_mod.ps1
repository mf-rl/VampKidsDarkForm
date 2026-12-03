$ErrorActionPreference = "Stop"

$root = $PSScriptRoot
if (Get-Process -Name "TS4_x64" -ErrorAction SilentlyContinue) {
    throw "Close The Sims 4 before installing VampKidsDarkForm."
}

py -3.12 (Join-Path $root "build_mod.py")
$game = Join-Path ([Environment]::GetFolderPath("MyDocuments")) "Electronic Arts\The Sims 4"
$mods = Join-Path $game "Mods\VampKidsDarkForm"
New-Item -ItemType Directory -Force $mods | Out-Null
Copy-Item -Force (Join-Path $root "dist\VampKidsDarkForm.ts4script") $mods
Copy-Item -Force (Join-Path $root "dist\VampKidsDarkForm.package") $mods
Write-Host "Installed VampKidsDarkForm to $mods. Requires Lot 51 Core Library 1.43 or newer. Restart the game."
