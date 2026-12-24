# teach-me 技能安装脚本（Windows PowerShell）
# 用法:
#   powershell -ExecutionPolicy Bypass -File .\install.ps1                 # 默认装到 ~\.agents\skills
#   powershell -ExecutionPolicy Bypass -File .\install.ps1 ~\.zcode\skills # 指定其他技能目录
param(
    [string]$TargetParent = (Join-Path $env:USERPROFILE ".agents\skills")
)

$ErrorActionPreference = "Stop"
$Src = Join-Path $PSScriptRoot "skills\teach-me"

if (-not (Test-Path (Join-Path $Src "SKILL.md"))) {
    Write-Error "找不到 $Src\SKILL.md，请在仓库根目录运行本脚本。"
}

$Target = Join-Path $TargetParent "teach-me"
New-Item -ItemType Directory -Force -Path $TargetParent | Out-Null
if (Test-Path $Target) { Remove-Item -Recurse -Force $Target }
Copy-Item -Recurse -Force $Src $Target

Write-Host "✅ teach-me 已安装到: $Target"
Write-Host ""
Write-Host "下一步:"
Write-Host "  1. 重启 ZCode（或新开会话），直接说「教我 Python」试试。"
Write-Host "  2. 学习档案默认存放在 ~\teach-me\（第一次会话自动建档）。"
Write-Host "     想换位置: 设置环境变量 TEACH_ME_HOME，或运行脚本时加 --dir。"
Write-Host "  3. 卸载: 删除 $Target 即可（~\teach-me 学习档案不受影响）。"
