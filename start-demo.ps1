# 启动《石器时代 2.5》单机 Demo
# 用法：右键“使用 PowerShell 运行”，或执行 pwsh -File .\start-demo.ps1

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

Write-Host "使用 Python: $python"
Start-Process -FilePath $python -ArgumentList '-m','assetforge','serve','--port','8777' -WorkingDirectory $tools
Start-Sleep -Seconds 3
Start-Process 'http://127.0.0.1:8777/play'
Write-Host 'Demo 已启动：http://127.0.0.1:8777/play'
