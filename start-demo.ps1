# 启动《石器时代 2.5》单机 Demo
# 默认：本机有原版数据时启动完整动态版（8777）；否则自动启动仓库自带的便携素材版（8790）。
# 用法：双击“启动Demo.bat”，或在 PowerShell 运行：
#   powershell -NoProfile -ExecutionPolicy Bypass -File .\start-demo.ps1
#   powershell -NoProfile -ExecutionPolicy Bypass -File .\start-demo.ps1 -Portable
param([switch]$Portable)

$root = Split-Path -Parent $MyInvocation.MyCommand.Path
$tools = Join-Path $root 'tools'

$candidates = @(
  'C:\Users\wdawe\.dsh\dsh-runtimes\dsh-primary-runtime\dependencies\python\python.exe',
  'python'
)
$python = $null
foreach ($c in $candidates) {
  if ($c -like '*\*') {
    if (Test-Path $c) { $python = $c; break }
  } else {
    $cmd = Get-Command $c -ErrorAction SilentlyContinue
    if ($cmd) { $python = $cmd.Source; break }
  }
}
if (-not $python) {
  Write-Host '未找到 Python，请先安装 Python 3.10+ 或修改本脚本里的路径。' -ForegroundColor Red
  Read-Host '按回车退出'
  exit 1
}

if ($env:SA_CLIENT_ROOT) { $clientRoot = $env:SA_CLIENT_ROOT } else { $clientRoot = Join-Path $root 'stoneage2.5' }
if ($env:SA_SERVER_DATA) { $serverData = $env:SA_SERVER_DATA } else { $serverData = Join-Path $root 'research\sa25-server\stone-age-master\gmsv\data' }
$clientReady = Test-Path (Join-Path $clientRoot 'data\adrn_15.bin')
$serverReady = Test-Path (Join-Path $serverData 'enemybase.txt')

if (-not $Portable -and $clientReady -and $serverReady) {
  Write-Host "完整动态版：使用本机原版素材与数据表"
  Start-Process -FilePath $python -ArgumentList '-m','assetforge','serve','--port','8777' -WorkingDirectory $tools
  $url = 'http://127.0.0.1:8777/play'
} else {
  $site = Join-Path $root 'game-runtime\web'
  if (-not (Test-Path (Join-Path $site 'play\index.html'))) {
    Write-Host '缺少便携素材目录 game-runtime\web；请完整同步仓库（git pull）。' -ForegroundColor Red
    Read-Host '按回车退出'
    exit 1
  }
  Write-Host '便携素材版：不需要原版客户端或服务端数据'
  Start-Process -FilePath $python -ArgumentList 'serve_static.py','--root',('"' + $site + '"'),'--port','8790' -WorkingDirectory $tools
  $url = 'http://127.0.0.1:8790/play/'
}

Start-Sleep -Seconds 3
Start-Process $url
Write-Host "Demo 已启动：$url"
