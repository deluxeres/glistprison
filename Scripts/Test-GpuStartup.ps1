param([string]$EngineRoot='D:/Games/UE_5.8',[int]$Runs=5,[switch]$EditorMode)
$ErrorActionPreference='Stop'
$projectRoot=Split-Path $PSScriptRoot -Parent
$editor=Join-Path $EngineRoot 'Engine/Binaries/Win64/UnrealEditor.exe'
$project=Join-Path $projectRoot 'GlistPrison.uproject'
$results=@()
$kind=if($EditorMode){'editor'}else{'repeat'}
for($index=1;$index -le $Runs;$index++) {
    $map='/Game/Maps/PrisonLayout'
    $log=Join-Path $projectRoot "Saved/gpu_startup_${kind}_$index.log"
    $args=@(('"'+$project+'"'),$map,'-RenderOffScreen','-ResX=1280','-ResY=800',
        '-benchmark','-benchmarkseconds=12','-fps=60','-unattended','-nosound',('-abslog="'+$log+'"'))
    if(!$EditorMode){$args+='-game'}
    Write-Output "Starting GPU render run $index/$Runs : $map"
    $process=Start-Process -FilePath $editor -ArgumentList $args -WindowStyle Hidden -PassThru
    $completed=$process.WaitForExit(60000)
    if(!$completed){Stop-Process -Id $process.Id -ErrorAction SilentlyContinue}
    $content=if(Test-Path -LiteralPath $log){[IO.File]::ReadAllText($log)}else{''}
    $bad=$content -match 'GPU crash detected|DXGI_ERROR_DEVICE_HUNG|GPU Crashed|Fatal error:'
    $configured=$content -match 'r.Lumen.DiffuseIndirect.AsyncCompute:0'
    $exitCode=if($completed){$process.ExitCode}else{-1}
    $passed=$completed -and $exitCode -eq 0 -and !$bad -and $configured -and $content -match 'LogExit: Exiting' -and $content -match 'FEngineLoop::Tick.Benchmarking'
    $results += [pscustomobject]@{Run=$index;Map=$map;Passed=$passed;ExitCode=$exitCode;ConfigApplied=$configured;Log=$log}
    $results | ConvertTo-Json -Depth 4 | Set-Content (Join-Path $projectRoot "Saved/gpu_startup_${kind}_results.json")
    Write-Output "GPU run $index : pass=$passed exit=$exitCode config=$configured"
    if(!$passed){throw "GPU startup validation failed. Inspect $log"}
}
