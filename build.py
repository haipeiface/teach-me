#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""teach-me 同步与校验脚本。

skills/teach-me 是唯一内容源。本脚本把它同步到 plugin/skills/teach-me
（插件形态），并校验三份清单（.zcode-plugin / .claude-plugin / 根级
marketplace.json）的名称、版本、描述一致。

改动技能内容后运行一次：python -I build.py
仓库根目录本身就是一个插件市场（.claude-plugin/marketplace.json），
clone 后无需构建即可通过插件市场安装。
"""

import json
import shutil
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent
SKILL_SRC = ROOT / "skills" / "teach-me"
PLUGIN_DIR = ROOT / "plugin"
DIST_INSIDE_PLUGIN = PLUGIN_DIR / "skills" / "teach-me"
MANIFESTS = [
    PLUGIN_DIR / ".zcode-plugin" / "plugin.json",
    PLUGIN_DIR / ".claude-plugin" / "plugin.json",
    ROOT / ".claude-plugin" / "marketplace.json",
]


def load(path):
    return json.loads(path.read_text(encoding="utf-8"))


def main():
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")

    zcode = load(MANIFESTS[0])
    claude = load(MANIFESTS[1])
    market = load(MANIFESTS[2])

    name = zcode["name"]
    version = zcode["version"]
    description = zcode["description"]

    if not (SKILL_SRC / "SKILL.md").is_file():
        sys.exit("错误: 找不到 skills/teach-me/SKILL.md")
    if claude != zcode:
        sys.exit("错误: .claude-plugin/plugin.json 与 .zcode-plugin/plugin.json 不一致，"
                 "请保持两份清单同步后重试。")
    entry = next((p for p in market["plugins"] if p["name"] == name), None)
    if entry is None:
        sys.exit(f"错误: 根级 marketplace.json 缺少 {name} 条目。")
    for key, want in (("source", "./plugin"), ("version", version), ("description", description)):
        if entry.get(key) != want:
            sys.exit(f"错误: marketplace.json 条目的 {key}={entry.get(key)!r}，应为 {want!r}。")

    if DIST_INSIDE_PLUGIN.exists():
        shutil.rmtree(DIST_INSIDE_PLUGIN)
    shutil.copytree(SKILL_SRC, DIST_INSIDE_PLUGIN)

    required = [
        DIST_INSIDE_PLUGIN / "SKILL.md",
        DIST_INSIDE_PLUGIN / "scripts" / "learn_state.py",
        DIST_INSIDE_PLUGIN / "references" / "modes.md",
        DIST_INSIDE_PLUGIN / "references" / "pedagogy.md",
        DIST_INSIDE_PLUGIN / "references" / "spaced-repetition.md",
        DIST_INSIDE_PLUGIN / "references" / "visuals.md",
        DIST_INSIDE_PLUGIN / "references" / "lecture-notes.md",
        DIST_INSIDE_PLUGIN / "assets" / "visual-template.html",
        DIST_INSIDE_PLUGIN / "assets" / "lecture-template.html",
    ]
    missing = [p for p in required if not p.is_file()]
    if missing:
        print("❌ 同步后缺失:", *missing, sep="\n  ")
        sys.exit(1)

    print(f"✅ 同步完成 v{version}")
    print(f"   内容源:     skills/teach-me")
    print(f"   插件副本:   {DIST_INSIDE_PLUGIN}")
    print(f"   市场清单:   .claude-plugin/marketplace.json（仓库根目录即市场）")
    print()
    print("发布检查: git add -A && git commit && git push")
    print("安装方式见 README（clone 安装 / 一键远程安装 / 插件市场安装）")


if __name__ == "__main__":
    main()
