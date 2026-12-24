#!/usr/bin/env bash
# teach-me 一键安装（直接从 GitHub 下载，无需先 clone 仓库）
# 用法:
#   curl -fsSL https://raw.githubusercontent.com/haipeiface/teach-me/main/remote-install.sh | bash
#   或下载后执行: ./remote-install.sh [目标父目录]   （默认 ~/.agents/skills）
#   换分支: BRANCH=dev ./remote-install.sh
set -euo pipefail

REPO="haipeiface/teach-me"
BRANCH="${BRANCH:-main}"
TARGET_PARENT="${1:-$HOME/.agents/skills}"

TMP="$(mktemp -d)"
trap 'rm -rf "$TMP"' EXIT

echo "⬇️  从 GitHub 下载 $REPO ($BRANCH) ..."
TARBALL="$TMP/teach-me.tar.gz"
if command -v curl >/dev/null 2>&1; then
    curl -fsSL "https://codeload.github.com/${REPO}/tar.gz/refs/heads/${BRANCH}" -o "$TARBALL"
else
    wget -qO "$TARBALL" "https://codeload.github.com/${REPO}/tar.gz/refs/heads/${BRANCH}"
fi
tar -xzf "$TARBALL" -C "$TMP"

SRC="$(find "$TMP" -maxdepth 3 -type d -name teach-me -path '*/skills/teach-me' | head -1)"
if [ -z "$SRC" ] || [ ! -f "$SRC/SKILL.md" ]; then
    echo "错误: 下载内容缺少 skills/teach-me/SKILL.md，请检查仓库。" >&2
    exit 1
fi

mkdir -p "$TARGET_PARENT"
rm -rf "$TARGET_PARENT/teach-me"
cp -r "$SRC" "$TARGET_PARENT/teach-me"

echo "✅ teach-me 已安装到: $TARGET_PARENT/teach-me"
echo ""
echo "下一步:"
echo "  1. 重启你的 agent（ZCode / Claude Code / 其他支持 SKILL.md 的工具），"
echo "     或新开会话，直接说「教我 Python」试试。"
echo "  2. 学习档案默认存放在 ~/teach-me/（第一次会话自动建档）。"
echo "  3. 卸载: 删除 $TARGET_PARENT/teach-me 即可。"
