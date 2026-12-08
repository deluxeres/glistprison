param([string]$EngineRoot = 'D:/Games/UE_5.8')
$ErrorActionPreference = 'Stop'
$projectRoot = Split-Path $PSScriptRoot -Parent
$editor = Join-Path $EngineRoot 'Engine/Binaries/Win64/UnrealEditor.exe'
$project = Join-Path $projectRoot 'GlistPrison.uproject'
if (!(Test-Path -LiteralPath $editor)) { throw "Unreal Editor not found: $editor" }
if (!(Test-Path -LiteralPath $project)) { throw "Project not found: $project" }
# Keep DX12/Lumen/VSM; serialize GPU compute as a startup compatibility workaround.
Start-Process -FilePath $editor -ArgumentList @(('"'+$project+'"'),'/Game/Maps/PrisonLayout_WallPreview_Worn','-ExecCmds="r.RDG.AsyncCompute 0"') -WindowStyle Hidden
