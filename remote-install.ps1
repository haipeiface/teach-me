# teach-me 一键安装（Windows PowerShell，直接从 GitHub 下载，无需 clone）
# 用法:
#   irm https://raw.githubusercontent.com/haipeiface/teach-me/main/remote-install.ps1 | iex
#   或下载后执行: powershell -ExecutionPolicy Bypass -File .\remote-install.ps1 [-TargetParent 目录]
param(
    [string]$TargetParent = (Join-Path $env:USERPROFILE ".agents\skills"),
    [string]$Branch = "main"
)
$ErrorActionPreference = "Stop"
try { [Net.ServicePointManager]::SecurityProtocol = [Net.ServicePointManager]::SecurityProtocol -bor [Net.SecurityProtocolType]::Tls12 } catch {}

$Repo = "haipeiface/teach-me"
$tmp = Join-Path $env:TEMP ("teach-me-" + [guid]::NewGuid().ToString("N"))
New-Item -ItemType Directory -Force -Path $tmp | Out-Null

Write-Host "⬇️  从 GitHub 下载 $Repo ($Branch) ..."
$zip = Join-Path $tmp "teach-me.zip"
Invoke-WebRequest "https://codeload.github.com/$Repo/zip/refs/heads/$Branch" -OutFile $zip
Expand-Archive $zip -DestinationPath $tmp -Force

$src = Get-ChildItem $tmp -Directory |
    Where-Object { Test-Path (Join-Path $_.FullName "skills\teach-me\SKILL.md") } |
    Select-Object -First 1
if (-not $src) {
    Remove-Item -Recurse -Force $tmp
    Write-Error "下载内容缺少 skills/teach-me/SKILL.md，请检查仓库。"
    exit 1
}

$target = Join-Path $TargetParent "teach-me"
New-Item -ItemType Directory -Force -Path $TargetParent | Out-Null
if (Test-Path $target) { Remove-Item -Recurse -Force $target }
Copy-Item -Recurse (Join-Path $src.FullName "skills\teach-me") $target
Remove-Item -Recurse -Force $tmp

Write-Host "✅ teach-me 已安装到: $target"
Write-Host ""
Write-Host "下一步:"
Write-Host "  1. 重启你的 agent（ZCode / Claude Code / 其他支持 SKILL.md 的工具），"
Write-Host "     或新开会话，直接说「教我 Python」试试。"
Write-Host "  2. 学习档案默认存放在 ~\teach-me\（第一次会话自动建档）。"
Write-Host "  3. 卸载: 删除 $target 即可。"
