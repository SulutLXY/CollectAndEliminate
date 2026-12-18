param([ValidateSet('web-mobile','bytedance-mini-game')][string]$Platform='web-mobile')
$ErrorActionPreference='Stop'
$projectRoot=Split-Path -Parent $PSScriptRoot
$editorPath=if($env:COCOS_EDITOR_PATH){Join-Path $env:COCOS_EDITOR_PATH 'CocosCreator.exe'}else{'D:/CocosCreator/v3.8.8/CocosCreator.exe'}
if(!(Test-Path -LiteralPath $editorPath)){throw 'Cocos Creator executable not found. Set COCOS_EDITOR_PATH.'}
$configPath=Join-Path $projectRoot "configs/build/$Platform.json"
if($Platform -eq 'bytedance-mini-game' -and $env:DOUYIN_APP_ID){
    $config=Get-Content -LiteralPath $configPath -Raw -Encoding UTF8 | ConvertFrom-Json
    $config.packages.'bytedance-mini-game'.appid=$env:DOUYIN_APP_ID
    $configPath=Join-Path $projectRoot '.tmp/bytedance-build.local.json'
    $config | ConvertTo-Json -Depth 30 | Set-Content -LiteralPath $configPath -Encoding UTF8
}
$outputPath=Join-Path $projectRoot ".tmp/creator-$Platform.stdout.log"
$errorPath=Join-Path $projectRoot ".tmp/creator-$Platform.stderr.log"
$buildArgs=@('--project',('"'+$projectRoot+'"'),'--build',('"configPath='+$configPath+'"'))
$creatorBuild=Start-Process -FilePath $editorPath -ArgumentList $buildArgs -WorkingDirectory $projectRoot -WindowStyle Hidden -RedirectStandardOutput $outputPath -RedirectStandardError $errorPath -PassThru
$creatorBuild.WaitForExit()
Write-Output "Creator exit code: $($creatorBuild.ExitCode)"
Get-Content -LiteralPath $outputPath -Tail 15 -Encoding UTF8
if($creatorBuild.ExitCode -ne 0 -and $creatorBuild.ExitCode -ne 36){Get-Content -LiteralPath $errorPath -Tail 30 -Encoding UTF8;exit $creatorBuild.ExitCode}
