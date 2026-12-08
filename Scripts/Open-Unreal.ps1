param([string]$EngineRoot = 'D:/Games/UE_5.8')
$ErrorActionPreference = 'Stop'
$projectRoot = Split-Path $PSScriptRoot -Parent
$editor = Join-Path $EngineRoot 'Engine/Binaries/Win64/UnrealEditor.exe'
$project = Join-Path $projectRoot 'GlistPrison.uproject'
if (!(Test-Path -LiteralPath $editor)) { throw "Unreal Editor not found: $editor" }
if (!(Test-Path -LiteralPath $project)) { throw "Project not found: $project" }
# The persistent Lumen startup fix is in Config/DefaultEngine.ini; no console override needed.
Start-Process -FilePath $editor -ArgumentList @(('"'+$project+'"'),'/Game/Maps/PrisonLayout') -WindowStyle Hidden
