#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""teach-me 学习状态管理脚本。

持久化学习者的画像、学习路径、掌握度、记忆卡（SM-2 间隔复习）与错题本。
所有数据存放在一个工作区目录（默认 ~/teach-me，可用 --dir 或环境变量
TEACH_ME_HOME 覆盖），主体是 state.json。

仅用标准库，跨平台。
"""

import argparse
import json
import os
import shutil
import sys
import webbrowser
from datetime import date, timedelta
from pathlib import Path

STATE_VERSION = 1

# SM-2 门槛
EASE_MIN = 1.3
EASE_DEFAULT = 2.5
MASTERY_GATE = 80  # 推进到下一步所需的掌握度


# ---------------------------------------------------------------- utilities

def out(text=""):
    print(text)


def die(msg, code=1):
    print(f"错误: {msg}", file=sys.stderr)
    sys.exit(code)


def workspace_dir(args):
    d = getattr(args, "dir", None) or os.environ.get("TEACH_ME_HOME")
    return Path(d).expanduser() if d else Path.home() / "teach-me"


def state_path(ws):
    return ws / "state.json"


def load_state(ws, required=True):
    p = state_path(ws)
    if not p.exists():
        if required:
            die(f"未找到学习档案 {p}，请先运行 init 建档。")
        return None
    try:
        with open(p, encoding="utf-8") as f:
            state = json.load(f)
    except (json.JSONDecodeError, OSError) as e:
        die(f"读取 {p} 失败: {e}")
    # 兼容旧档案：卡片对象补上自身 id
    for cid, card in state.get("cards", {}).items():
        card.setdefault("id", cid)
    return state


def save_state(ws, state):
    ws.mkdir(parents=True, exist_ok=True)
    p = state_path(ws)
    tmp = p.with_suffix(".json.tmp")
    with open(tmp, "w", encoding="utf-8") as f:
        json.dump(state, f, ensure_ascii=False, indent=2)
        f.write("\n")
    os.replace(tmp, p)  # 原子替换，避免写一半损坏


def today() -> date:
    return date.today()


def fmt_bars(score, width=10):
    score = max(0, min(100, int(score)))
    filled = round(score / 100 * width)
    return "[" + "█" * filled + "░" * (width - filled) + f"] {score}%"


def new_state():
    return {
        "version": STATE_VERSION,
        "created": today().isoformat(),
        "profile": {
            "goal": None,        # 学习目标
            "background": None,  # 已有基础
            "style": None,       # 偏好的教学风格
            "language": None,    # 教学语言
        },
        "profile_notes": [],     # 补充备注
        "topics": {},            # name -> topic 对象
        "cards": {},             # id -> card 对象
        "card_seq": {},          # topic -> 已发出的卡片序号
        "mistakes": [],          # 错题列表
        "mistake_seq": 0,
        "sessions": [],          # 会话日志
    }


# ---------------------------------------------------------------- commands

def cmd_init(args):
    ws = workspace_dir(args)
    p = state_path(ws)
    if p.exists() and not args.force:
        die(f"{p} 已存在。如需重建请加 --force（旧档案会自动备份）。")
    if p.exists() and args.force:
        backup = ws / f"state.backup-{today().isoformat()}.json"
        shutil.copy2(p, backup)
        out(f"📦 旧档案已备份: {backup.name}")
    st = new_state()
    save_state(ws, st)
    readme = ws / "README.md"
    readme.write_text(
        "# teach-me 学习档案\n\n"
        "这个目录是你的私人学习档案，由 teach-me 技能维护：\n\n"
        "- `state.json` — 全部数据：画像 / 学习路径 / 掌握度 / 记忆卡 / 错题本 / 会话日志\n"
        "- `notes/` — 生成的讲义（自包含 HTML，离线双击即看）\n"
        "- `visuals/` — 独立图解页\n\n"
        "提示：把本目录放进网盘或 git 仓库即可在多台设备间同步学习进度。\n"
        "换个机器时用 `--dir` 指向同步目录，或设置环境变量 TEACH_ME_HOME。\n",
        encoding="utf-8",
    )
    out(f"✅ 学习档案已建立: {p}")
    out("下一步: set-profile 写入画像，add-topic 创建学习路径。")


def cmd_show(args):
    ws = workspace_dir(args)
    st = load_state(ws)
    if args.json:
        out(json.dumps(st, ensure_ascii=False, indent=2))
        return

    due_cards = due_list(st)
    p = st["profile"]
    meta = " | ".join(
        f"{k}: {v}" for k, v in
        (("目标", p.get("goal")), ("背景", p.get("background")),
         ("风格", p.get("style")), ("语言", p.get("language")))
        if v
    )
    out("═" * 62)
    out(f"📚 学习档案  ({ws})")
    out("═" * 62)
    out(f"👤 画像: {meta or '（未设置 — 用 set-profile 补充）'}")
    for note in st["profile_notes"]:
        out(f"   📌 {note}")
    out()

    if st["topics"]:
        out(f"📖 学习主题 ({len(st['topics'])}):")
        for name, t in st["topics"].items():
            path, cur, scores = t["path"], t["current"], t["step_scores"]
            done = sum(1 for s in path if scores.get(s, 0) >= MASTERY_GATE)
            overall = round(sum(scores.get(s, 0) for s in path) / max(1, len(path)))
            arrow = " ▶" if t.get("status") == "learning" else "  "
            out(f"  {arrow} {name} — 第 {min(cur + 1, len(path))}/{len(path)} 步 · "
                f"通过 {done}/{len(path)} · 总体 {overall}%")
            for i, step in enumerate(path):
                sc = scores.get(step, 0)
                mark = "✅" if sc >= MASTERY_GATE else ("▶" if i == cur else " ")
                out(f"      {mark} {fmt_bars(sc)} {i + 1}. {step}")
        out()

    out(f"🃏 记忆卡: {len(st['cards'])} 张 · 今日到期: {len(due_cards)}")
    out(f"❌ 错题本: {sum(1 for m in st['mistakes'] if not m['resolved'])} 道未解决"
        + (f"（最早 {min(m['date'] for m in st['mistakes'] if not m['resolved'])}）"
           if any(not m["resolved"] for m in st["mistakes"]) else ""))
    if st["sessions"]:
        out("🗓 最近会话:")
        for s in st["sessions"][-3:]:
            out(f"   {s['date']}  {s['summary']}")
    out("═" * 62)


def cmd_set_profile(args):
    ws = workspace_dir(args)
    st = load_state(ws)
    changed = []
    for field in ("goal", "background", "style", "language"):
        v = getattr(args, field)
        if v is not None:
            st["profile"][field] = v
            changed.append(field)
    if args.note:
        st["profile_notes"].append(args.note)
        changed.append("note")
    if not changed:
        die("没有要写入的字段。可用: --goal --background --style --language --note")
    save_state(ws, st)
    out(f"✅ 画像已更新: {', '.join(changed)}")


def cmd_add_topic(args):
    ws = workspace_dir(args)
    st = load_state(ws)
    name = args.name.strip()
    if not name:
        die("主题名不能为空。")
    steps = [s.strip() for s in args.steps.split(args.sep) if s.strip()]
    if not steps:
        die("学习路径不能为空。用 --steps '步骤1;步骤2;...' 按依赖顺序给出。")
    if name in st["topics"]:
        die(f"主题 {name} 已存在。如需重排路径请手工编辑 state.json。")
    st["topics"][name] = {
        "path": steps,
        "current": 0,
        "step_scores": {},
        "status": "learning",
        "created": today().isoformat(),
    }
    save_state(ws, st)
    out(f"✅ 主题 [{name}] 已创建，路径 {len(steps)} 步:")
    for i, s in enumerate(steps, 1):
        out(f"   {i}. {s}")


def get_topic(st, name):
    t = st["topics"].get(name)
    if t is None:
        die(f"主题 {name} 不存在。现有: {', '.join(st['topics']) or '（无）'}")
    return t


def cmd_rate(args):
    ws = workspace_dir(args)
    st = load_state(ws)
    t = get_topic(st, args.name)
    step = t["path"][min(t["current"], len(t["path"]) - 1)]
    if args.step:
        if args.step not in t["path"]:
            die(f"步骤 [{args.step}] 不在 {args.name} 的路径中。")
        step = args.step
    t["step_scores"][step] = args.score
    if args.score >= MASTERY_GATE and t["current"] == t["path"].index(step) \
            and t["current"] < len(t["path"]) - 1:
        out(f"💡 [{step}] 已达门槛（{MASTERY_GATE}%），记得 advance 推进到下一步。")
    save_state(ws, st)
    out(f"✅ [{args.name}] {step} → {args.score}%")


def cmd_advance(args):
    ws = workspace_dir(args)
    st = load_state(ws)
    t = get_topic(st, args.name)
    cur = t["current"]
    step = t["path"][cur]
    score = t["step_scores"].get(step, 0)
    if score < MASTERY_GATE and not args.force:
        die(f"当前步骤 [{step}] 掌握度 {score}% < {MASTERY_GATE}%，"
            f"未达门槛。确要跳过请加 --force。")
    if cur >= len(t["path"]) - 1:
        t["status"] = "mastered"
        save_state(ws, st)
        out(f"🎉 [{args.name}] 全部步骤完成，标记为已掌握！")
        return
    t["current"] = cur + 1
    nxt = t["path"][t["current"]]
    save_state(ws, st)
    out(f"✅ [{args.name}] 推进到第 {t['current'] + 1}/{len(t['path'])} 步: {nxt}")


# ---------------------------------------------------------------- cards (SM-2)

def new_card(topic, front, back):
    return {
        "topic": topic,
        "front": front,
        "back": back,
        "ease": EASE_DEFAULT,
        "interval": 0,     # 天；0 表示新卡
        "reps": 0,         # 连续答对次数
        "lapses": 0,       # 遗忘次数
        "due": today().isoformat(),
        "last_review": None,
        "created": today().isoformat(),
    }


def card_id(st, topic):
    seq = st["card_seq"].get(topic, 0) + 1
    st["card_seq"][topic] = seq
    return f"{topic}-{seq:04d}"


def sm2(card, quality, on_date):
    """按 SM-2 算法更新一张卡。quality: 0-5，>=3 视为通过。"""
    q = quality
    if q >= 3:
        if card["reps"] == 0:
            card["interval"] = 1
        elif card["reps"] == 1:
            card["interval"] = 6
        else:
            card["interval"] = max(1, round(card["interval"] * card["ease"]))
        card["reps"] += 1
    else:
        card["reps"] = 0
        card["interval"] = 1
        card["lapses"] += 1
    card["ease"] = max(EASE_MIN, card["ease"] + (0.1 - (5 - q) * (0.08 + (5 - q) * 0.02)))
    card["due"] = (on_date + timedelta(days=card["interval"])).isoformat()
    card["last_review"] = on_date.isoformat()


def _parse_cards_json(raw, topic):
    try:
        items = json.loads(raw)
    except json.JSONDecodeError as e:
        die(f"JSON 解析失败: {e}")
    if not isinstance(items, list) or not items:
        die("期望一个非空的 JSON 数组，每项 {\"front\": ..., \"back\": ...}。")
    cards = []
    for it in items:
        if not isinstance(it, dict) or "front" not in it:
            die(f"卡片缺少 front 字段: {it!r}")
        cards.append((str(it["front"]), str(it.get("back", ""))))
    return cards


def cmd_add_cards(args):
    ws = workspace_dir(args)
    st = load_state(ws)
    topic = args.topic.strip()
    if args.infile:
        raw = Path(args.infile).read_text(encoding="utf-8")
    elif args.inline == "-":
        raw = sys.stdin.read()
    else:
        raw = args.inline
    if raw is None:
        die("请用 --json 传入 JSON 数组，或 --json - 从 stdin 读。")
    pairs = _parse_cards_json(raw, topic)
    ids = []
    for front, back in pairs:
        cid = card_id(st, topic)
        card = new_card(topic, front, back)
        card["id"] = cid
        st["cards"][cid] = card
        ids.append(cid)
    save_state(ws, st)
    out(f"✅ 已为 [{topic}] 添加 {len(ids)} 张卡: {', '.join(ids)}")


def due_list(st):
    t = today().isoformat()
    return sorted(
        (c for c in st["cards"].values() if c["due"] <= t),
        key=lambda c: (c["due"], c["created"]),
    )


def cmd_due(args):
    ws = workspace_dir(args)
    st = load_state(ws)
    cards = due_list(st)
    if args.json:
        out(json.dumps({"count": len(cards), "cards": cards}, ensure_ascii=False, indent=2))
        return
    if not cards:
        out("🎉 今日没有到期的复习卡。")
        return
    out(f"🃏 今日到期 ({len(cards)}):")
    for c in cards:
        back = c["back"]
        back = back[:48] + "…" if len(back) > 48 else back
        tag = "新卡" if c["reps"] == 0 and c["interval"] == 0 else f"间隔{c['interval']}天"
        out(f"  {c['id']} [{c['topic']}] ({tag})")
        out(f"    问: {c['front']}")
        out(f"    答: {back}")


def cmd_answer(args):
    ws = workspace_dir(args)
    st = load_state(ws)
    card = st["cards"].get(args.card_id)
    if card is None:
        die(f"卡片 {args.card_id} 不存在。用 due 查看卡片 ID。")
    on = date.fromisoformat(args.date) if args.date else today()
    old = f"间隔{card['interval']}天" if card["interval"] else "新卡"
    sm2(card, args.quality, on)
    save_state(ws, st)
    verdict = "✅ 通过" if args.quality >= 3 else "🔁 遗忘，重置"
    out(f"{verdict}  {args.card_id} ({old} → 间隔{card['interval']}天, "
        f"ease {card['ease']:.2f})  下次复习: {card['due']}")


# ---------------------------------------------------------------- mistakes

def cmd_add_mistake(args):
    ws = workspace_dir(args)
    st = load_state(ws)
    st["mistake_seq"] += 1
    mid = f"m-{st['mistake_seq']:04d}"
    st["mistakes"].append({
        "id": mid,
        "topic": args.topic.strip(),
        "q": args.q,
        "my_answer": args.my_answer or "",
        "correct": args.correct,
        "lesson": args.lesson or "",
        "date": today().isoformat(),
        "resolved": False,
    })
    save_state(ws, st)
    out(f"✅ 错题已收录 {mid}（第 {sum(1 for m in st['mistakes'] if not m['resolved'])} 道未解决）")


def cmd_solve_mistake(args):
    ws = workspace_dir(args)
    st = load_state(ws)
    for m in st["mistakes"]:
        if m["id"] == args.mistake_id:
            m["resolved"] = True
            save_state(ws, st)
            out(f"🎉 错题 {args.mistake_id} 已标记解决。")
            return
    die(f"错题 {args.mistake_id} 不存在。")


# ---------------------------------------------------------------- sessions

def cmd_log(args):
    ws = workspace_dir(args)
    st = load_state(ws)
    st["sessions"].append({
        "date": today().isoformat(),
        "summary": args.summary,
        "topics": args.topics or [],
    })
    st["sessions"] = st["sessions"][-100:]  # 只保留最近 100 条
    save_state(ws, st)
    out(f"✅ 会话已记录: {args.summary}")


def cmd_open(args):
    """在默认浏览器打开讲义/图解；裸文件名自动到 notes/ 与 visuals/ 下解析。"""
    p = Path(args.file).expanduser()
    if not p.is_absolute() and not p.exists():
        for sub in ("notes", "visuals"):  # 讲义优先，其次独立图解
            cand = workspace_dir(args) / sub / args.file
            if cand.exists():
                p = cand
                break
    if not p.exists():
        die(f"文件不存在: {p}（讲义在档案目录 notes/ 下，独立图解在 visuals/ 下）")
    target = p.resolve()
    ok = webbrowser.open(target.as_uri())
    prefix = "✅ 已在浏览器打开" if ok else "⚠️ 未能自动打开，请手动双击"
    out(f"{prefix}: {target}")


# ---------------------------------------------------------------- parser

def build_parser():
    ap = argparse.ArgumentParser(
        prog="learn_state.py",
        description="teach-me 学习状态管理（画像/路径/掌握度/SM-2记忆卡/错题本）",
    )
    sub = ap.add_subparsers(dest="cmd", required=True)

    def add(name, help_, **kw):
        p = sub.add_parser(name, help=help_)
        p.add_argument("--dir", help="工作区目录（默认 ~/teach-me，可用 TEACH_ME_HOME 覆盖）")
        return p

    p = add("init", "初始化学习档案")
    p.add_argument("--force", action="store_true", help="已存在时重建（清空数据！）")
    p.set_defaults(fn=cmd_init)

    p = add("show", "查看学习档案总览")
    p.add_argument("--json", action="store_true", help="输出原始 JSON")
    p.set_defaults(fn=cmd_show)

    p = add("set-profile", "写入学习者画像")
    for f, h in (("goal", "学习目标"), ("background", "已有基础"),
                 ("style", "偏好教学风格"), ("language", "教学语言")):
        p.add_argument(f"--{f}", help=h)
    p.add_argument("--note", help="追加一条画像备注")
    p.set_defaults(fn=cmd_set_profile)

    p = add("add-topic", "创建学习主题与路径")
    p.add_argument("name", help="主题名（如 python、微积分）")
    p.add_argument("--steps", required=True, help="按依赖顺序的学习路径")
    p.add_argument("--sep", default=";", help="步骤分隔符（默认 ;）")
    p.set_defaults(fn=cmd_add_topic)

    p = add("rate", "给当前（或指定）步骤打掌握度分")
    p.add_argument("name", help="主题名")
    p.add_argument("score", type=int, help="掌握度 0-100")
    p.add_argument("--step", help="不填则评当前步骤")
    p.set_defaults(fn=cmd_rate)

    p = add("advance", "推进到下一步（需当前步骤 ≥80%%，--force 可跳过）")
    p.add_argument("name", help="主题名")
    p.add_argument("--force", action="store_true")
    p.set_defaults(fn=cmd_advance)

    p = add("add-card", "添加单张记忆卡")
    p.add_argument("--topic", required=True)
    p.add_argument("--front", required=True, help="问题面")
    p.add_argument("--back", default="", help="答案面")
    p.set_defaults(fn=lambda a: _add_single(a))

    p = add("add-cards", "批量添加记忆卡")
    p.add_argument("--topic", required=True)
    p.add_argument("--json", dest="inline", nargs="?", const="-",
                   help="JSON 数组字符串，或留空从 stdin 读")
    p.add_argument("--file", dest="infile", help="从 JSON 文件读")
    p.set_defaults(fn=cmd_add_cards)

    p = add("due", "列出今日到期卡片")
    p.add_argument("--json", action="store_true")
    p.set_defaults(fn=cmd_due)

    p = add("answer", "给到期卡打分（SM-2）")
    p.add_argument("card_id")
    p.add_argument("quality", type=int, choices=range(0, 6),
                   help="0=完全不会 1=想不起 2=想起一半 3=费劲想起 4=略想即得 5=秒答")
    p.add_argument("--date", help="覆盖今天（调试用），YYYY-MM-DD")
    p.set_defaults(fn=cmd_answer)

    p = add("add-mistake", "收录一道错题")
    p.add_argument("--topic", required=True)
    p.add_argument("--q", required=True, help="题目/问题")
    p.add_argument("--my-answer", help="学习者当时的错误答案")
    p.add_argument("--correct", required=True, help="正确答案/关键点")
    p.add_argument("--lesson", help="错因教训")
    p.set_defaults(fn=cmd_add_mistake)

    p = add("solve-mistake", "错题重做通过，标记解决")
    p.add_argument("mistake_id")
    p.set_defaults(fn=cmd_solve_mistake)

    p = add("log", "记录一次学习会话")
    p.add_argument("--summary", required=True, help="一句话摘要")
    p.add_argument("--topics", nargs="*", help="涉及的主题")
    p.set_defaults(fn=cmd_log)

    p = add("open", "在默认浏览器打开文件（可视化图解）")
    p.add_argument("file", help="路径或文件名（只给文件名时自动到档案 visuals/ 下找）")
    p.set_defaults(fn=cmd_open)

    return ap


def _add_single(a):
    """把 add-card 的单卡参数转成批量入口复用。"""
    payload = json.dumps([{"front": a.front, "back": a.back}], ensure_ascii=False)
    a.inline = payload
    a.infile = None
    cmd_add_cards(a)


def main(argv=None):
    for stream in (sys.stdout, sys.stderr, sys.stdin):
        if hasattr(stream, "reconfigure"):
            stream.reconfigure(encoding="utf-8", errors="replace")
    args = build_parser().parse_args(argv)
    args.fn(args)


if __name__ == "__main__":
    main()
