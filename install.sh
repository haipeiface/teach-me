#!/usr/bin/env bash
# teach-me 技能安装脚本（跨工具通用）
# 用法: ./install.sh [目标目录的父目录]
#   ./install.sh                    # 默认安装到 ~/.agents/skills（跨工具标准位置）
#   ./install.sh ~/.zcode/skills    # 安装到 ZCode 用户技能目录
#   ./install.sh ~/.claude/skills   # 安装到 Claude Code 技能目录
set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
SRC="$SCRIPT_DIR/skills/teach-me"
TARGET_PARENT="${1:-$HOME/.agents/skills}"

if [ ! -f "$SRC/SKILL.md" ]; then
    echo "错误: 找不到 $SRC/SKILL.md，请在仓库根目录运行本脚本。" >&2
    exit 1
fi

TARGET="$TARGET_PARENT/teach-me"
mkdir -p "$TARGET_PARENT"
rm -rf "$TARGET"
cp -r "$SRC" "$TARGET"

echo "✅ teach-me 已安装到: $TARGET"
echo ""
echo "下一步:"
echo "  1. 重启 ZCode（或新开会话），直接说「教我 Python」试试。"
echo "  2. 学习档案默认存放在 ~/teach-me/（第一次会话自动建档）。"
echo "     想换位置: 设置环境变量 TEACH_ME_HOME，或运行脚本时加 --dir。"
echo "  3. 卸载: 删除 $TARGET 即可（~/teach-me 学习档案不受影响）。"
