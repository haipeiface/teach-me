# teach-me · 私教 · 教我学

一个可移植的 AI 私人导师技能（Skill）：不是"把知识摆在你面前"，而是**确保知识进入你的脑子**。任何支持 SKILL.md 约定的 agent（ZCode / Claude Code / 其他）都能安装。

```
诊断 → 教学 → 验证 → 复习    （每次会话的闭环）
```

- **先给成品，再谈互动**：说"教我X" → 默认直接产出一份**完整带图解的讲义**（自包含 HTML，离线可看、可打印、存档可回查），不连环提问——提问和测验只在用户点名时才出现
- **七种模式**：📖 讲义（默认）/ 🔍 深入讲解 / 🏛 苏格拉底追问 / 💬 费曼复述检验 / ✏️ 刷题 / 📝 测验 / 🔁 复习（后五种显式选择才进入）
- **HTML 图解可视化**：结构/过程/几何类概念自动生成交互式 HTML 页面（深色主题、←→ 键步进、零外部依赖离线可开）
- **持久化学习档案**（`~/teach-me/`）：画像、学习路径、每步掌握度、错题本、会话日志、图解库
- **SM-2 间隔复习**：知识变记忆卡，按遗忘曲线自动排复习
- **掌握度硬门槛**：每步 ≥80% 才推进，防"感觉会了"

## 安装（任意 agent，四选一）

### 方式 ① 一键远程安装（无需 clone）

Git Bash / Linux / macOS：

```bash
curl -fsSL https://raw.githubusercontent.com/haipeiface/teach-me/main/remote-install.sh | bash
```

Windows PowerShell：

```powershell
irm https://raw.githubusercontent.com/haipeiface/teach-me/main/remote-install.ps1 | iex
```

装到哪默认是 `~/.agents/skills/`（跨工具标准位置）；脚本第一个参数可指定其他父目录（如 `~/.zcode/skills`）。

### 方式 ② clone 后安装

```bash
git clone https://github.com/haipeiface/teach-me.git
cd teach-me
./install.sh                      # 或: ./install.sh ~/.zcode/skills 指定目标
# Windows: powershell -ExecutionPolicy Bypass -File .\install.ps1
```

等价的手动方式：把 `skills/teach-me/` 整个目录拷到任何技能目录即可——技能本体零依赖（Python 标准库），跨平台。

### 方式 ③ 插件市场安装（可更新、可管理）

**ZCode**：clone 后打开 **插件市场 → 添加 → 添加插件市场**，粘贴仓库根目录（仓库自带 `.claude-plugin/marketplace.json`，根目录即市场）→ 在市场中安装 `teach-me`。

**Claude Code**：

```
/plugin marketplace add haipeiface/teach-me
/plugin install teach-me
```

装完**重启 agent 或新开会话**生效。同名技能 `~/.zcode/skills/` 优先于 `~/.agents/skills/`。

## 使用示例

```
教我 Python                    ← 生成一份完整带图解的讲义，浏览器打开即读
教我 SQL，我要做数据分析        ← 只有目标显著改变内容时才问这一个问题
第 3 章的闭包还是没懂           ← 深入讲解：重讲该节点，不反问测验
我不懂为什么快排是 O(nlogn)     ← 点名苏格拉底，问题带你想通
我给你讲讲 HTTP 缓存，你听听    ← 费曼模式，它挑你的漏洞
考考我，昨天学的部分            ← 测验模式，出成绩单
复习                           ← 清今天到期的记忆卡，重考错题
```

日常提问（"Python 怎么读文件？"）不受影响——只有"想学会"的意图才触发上课。

## 目录结构

```
├── skills/teach-me/          技能本体（可移植的最小单元，唯一内容源）
│   ├── SKILL.md              主文件：身份、铁律、会话协议、模式速查
│   ├── references/           lecture-notes(讲义规范) / modes(七模式手册)
│   │                         / pedagogy(教学法) / spaced-repetition(间隔复习) / visuals(图解)
│   ├── assets/
│   │   ├── lecture-template.html  讲义底版（深色主题/打印友好/步进图/折叠自测）
│   │   ├── example-lecture.html   完整成品范例（照着它的结构与口吻写）
│   │   └── visual-template.html   独立图解页底版
│   └── scripts/
│       └── learn_state.py    学习档案 CLI（画像/路径/SM-2/错题/打开讲义与图解）
├── plugin/                   插件形态（双清单：.zcode-plugin + .claude-plugin）
│   └── skills/teach-me/      由 build.py 从 skills/ 同步
├── .claude-plugin/marketplace.json   仓库根目录即插件市场
├── install.sh / install.ps1  本地 clone 安装
├── remote-install.sh / .ps1  远程一键安装（curl/irm）
└── build.py                  skills/ → plugin/ 同步 + 三份清单一致性校验
```

## 学习档案 & 多机同步

- 档案默认在 `~/teach-me/`，主体是 `state.json`（纯 JSON），讲义在 `notes/`，独立图解在 `visuals/`
- 多台设备：把 `~/teach-me/` 放进网盘/git，各机器设 `TEACH_ME_HOME` 指向同步目录
- 卸载技能不影响档案；删档案目录 = 重置进度

## 更新 / 卸载 / 开发

- 更新：重跑一键安装脚本即可覆盖到最新版；插件市场安装的在市场里点更新
- 卸载：删除技能目录（如 `~/.agents/skills/teach-me/`）
- 开发：改 `skills/teach-me/` 后运行 `python -I build.py` 同步到插件形态并校验清单版本一致，然后 bump `plugin.json` 版本号、push

## License

[MIT](LICENSE)
