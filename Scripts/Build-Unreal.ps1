param([string]$EngineRoot = 'D:/Games/UE_5.8', [string]$SdkRoot = 'D:/CodexTemp/glist-toolchain/autosdk')
$ErrorActionPreference = 'Stop'
$projectRoot = Split-Path $PSScriptRoot -Parent
if (Test-Path -LiteralPath $SdkRoot) { $env:UE_SDKS_ROOT = $SdkRoot }
& "$EngineRoot/Engine/Build/BatchFiles/Build.bat" GlistPrisonEditor Win64 Development "-Project=$projectRoot/GlistPrison.uproject" -NoHotReloadFromIDE -DisableLiveCoding -Compiler=VisualStudio2022 -MaxParallelActions=2
exit $LASTEXITCODE
