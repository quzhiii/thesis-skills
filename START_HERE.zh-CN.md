# Thesis Skills｜第一次使用从这里开始

如果你第一次打开这个仓库，先不要安装完整 LaTeX 环境，也不用先读完所有模块文档。

准备 Python 和 Git 后（下载时间因网络而异），你可以先用 **约 3 分钟跑通内置 demo**，确认 Thesis Skills 到底会检查什么、会输出什么，再决定是否接入自己的论文。

## 先判断：你属于哪一种情况？

| 你的情况 | 建议入口 |
|---|---|
| 我只想看看这个工具有没有用 | 走下面的「3 分钟体验」 |
| 我使用本地 AI Agent | 先看 [三个原生 Skill 的安装方式与验证范围](docs/skills.md)，也可按下方命令体验 |
| 我已经有 LaTeX 论文 | 先跑 `--skip-compile`，再按需要接入编译检查 |
| 我主要使用 Word | 当前开源版更适合 Word ↔ LaTeX 审阅交接；直接面向 Word 用户的更低门槛入口仍在后续产品方向中 |
| 我想检查 AI 给我的参考文献 | 先看 Citation Integrity，再按需要运行外部验证 / hallucination-risk / claim-citation 流程 |
| 我快提交论文了 | 先看 readiness gate，再运行 final-delivery / final-audit 流程 |

---

## 3 分钟体验：只需要 Python 3.10+ 和 Git

### 1. 下载项目

```bash
git clone https://github.com/quzhiii/thesis-skills.git
cd thesis-skills
```

### 2. 跑内置最小示例

macOS / Linux：

```bash
python run_check_once.py \
  --project-root examples/minimal-latex-project \
  --ruleset university-generic \
  --skip-compile
```

Windows PowerShell：

```powershell
python run_check_once.py `
  --project-root examples/minimal-latex-project `
  --ruleset university-generic `
  --skip-compile
```

> 这一步使用 `--skip-compile`，**不需要安装 LaTeX**。通用示例必须显式选 `university-generic`；CLI 默认清华规则。

### 3. 看结果

打开：

```text
examples/minimal-latex-project/reports/
```

第一次只看两个文件：

1. `readiness-report.json`：总体是 `PASS / WARN / BLOCK` 中的哪一种，以及下一步该处理什么。
2. `run-summary.json`：每个检查步骤有没有正常运行。

如果你想继续看具体问题，再打开对应的 reference / language / format / content 报告。

---

## 接入自己的 LaTeX 论文

先做一次不编译的 smoke test：

```bash
python run_check_once.py \
  --project-root path/to/your/thesis \
  --ruleset university-generic \
  --skip-compile
```

如果你已经有可用的 LaTeX 环境和编译日志，再去掉 `--skip-compile`，把 compile evidence 一起纳入 readiness gate。

完整说明见：[`docs/quickstart.md`](docs/quickstart.md)。

---

## 你会得到什么？

Thesis Skills 当前主要输出四类结果：

- **检查结果**：引用、语言、格式、内容、编译证据；
- **引用证据**：Citation Integrity、外部元数据验证、hallucination-risk、claim-citation support triage；
- **提交前判断**：Readiness Gate 与 Final Audit；
- **交接材料**：本地 HTML 报告、reference ledger、review-friendly Word export、答辩准备材料。

它的目标是把论文后期那些重复、容易遗漏、需要反复核对的工作变成可检查、可重复、可审阅的流程。

---

## 先记住 4 个边界

1. **它不会替你写论文正文。**
2. **它不会把“数据库没有匹配到”直接判成假文献。** 高风险信号用于人工复核。
3. **自动修复是 bounded / preview-first。** 先看改什么，再显式决定是否应用。
4. **当前 Word 能力以审阅交接为主。** LaTeX → Word 的 first-class contract 是 review-friendly export，不承诺所有复杂 LaTeX 构造无损 round-trip，也不等同于 Word 原生插件。

---

## 如果你要完整配置环境

当你准备正式用自己的学校模板、完整编译 PDF、处理字体和宏包时，再看：

[`docs/getting-started-zh.md`](docs/getting-started-zh.md)

这份长教程会讲 Python、TeX Live / MacTeX、VS Code、模板和完整环境配置。它是「完整使用路线」，不应该成为第一次体验这个项目的前置门槛。

---

## 进一步阅读

- [中文 README](README.zh-CN.md)
- [3 分钟 Quickstart](docs/quickstart.md)
- [输出样例](docs/examples.md)
- [当前能力与 roadmap](docs/roadmap.md)
- [在线展示](https://quzhiii.github.io/thesis-skills/)
