# sazanqi 启动器（《石器时代 2.5》单机版）
# 默认：启动数据库驱动的 clean-game（8790）。数据库是游戏唯一内容源。
# 开发时才用 -DevServer 启动读取原始数据的桌面动态服务（8777）。
# 用法：双击“启动Demo.bat”，或在 PowerShell 运行：
#   powershell -NoProfile -ExecutionPolicy Bypass -File .\start-sazhanqi.ps1
#   powershell -NoProfile -ExecutionPolicy Bypass -File .\start-sazhanqi.ps1 -DevServer
param([switch]$Portable, [switch]$DevServer)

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

if ($DevServer -and $clientReady -and $serverReady) {
  Write-Host "开发动态版：使用本机原版素材与数据表（不是默认游戏）"
  Start-Process -FilePath $python -ArgumentList '-m','assetforge','serve','--port','8777' -WorkingDirectory $tools
  $url = 'http://127.0.0.1:8777/play'
} else {
  $site = Join-Path $root 'clean-game'
  if (-not (Test-Path (Join-Path $site 'web\play\index.html')) -or
      -not (Test-Path (Join-Path $site 'web\api\play\unit-image'))) {
    Write-Host '缺少 clean-game 页面或运行时图片；git clone 后请先运行 python tools\extract_image_pack.py。' -ForegroundColor Red
    Read-Host '按回车退出'
    exit 1
  }
  Write-Host '游戏本体：由 clean-game/content.db 提供全部内容'
  Start-Process -FilePath $python -ArgumentList 'server.py','--port','8790' -WorkingDirectory $site
  $url = 'http://127.0.0.1:8790/play/'
}

Start-Sleep -Seconds 3
Start-Process $url
Write-Host "sazhanqi 已启动：$url"
