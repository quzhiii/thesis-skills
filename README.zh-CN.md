# Thesis Skills v3.6.0

<div align="center">

**用于引用同步、格式检查、审阅交接和提交前 readiness 检查的确定性论文工作流工具。**

在导师、评审或学校发现之前，先自己发现论文里的引用、格式和提交准备问题——用可检查、可复现、可审计的报告，替代一轮又一轮的人工核对。

[![Python](https://img.shields.io/badge/python-3.10%2B-blue?logo=python&logoColor=white)](https://www.python.org/)
[![License](https://img.shields.io/github/license/quzhiii/thesis-skills)](LICENSE)
[![Platform](https://img.shields.io/badge/platform-Windows%20%7C%20Linux%20%7C%20macOS-lightgrey)](https://github.com/quzhiii/thesis-skills)
[![Showcase](https://img.shields.io/badge/展示页面-在线-success)](https://quzhiii.github.io/thesis-skills)

**中文文档** · [English](README.md) · [展示页面](https://quzhiii.github.io/thesis-skills)

[3 分钟上手](#3-分钟跑通第一次检查无需-latex) · [选你的入口](#三类人两个入口) · [报告预览](#真实报告长什么样) · [输入与产物](#输入与产物) · [v3.6.0 亮点](#v360-有哪些更新) · [输出](#输出) · [使用场景](#使用场景) · [教程](#教程) · [规则包](#规则包) · [更新同步](#如何同步后续更新) · [边界](#边界)

</div>

---

## 3 分钟跑通第一次检查（无需 LaTeX）

准备好 Git 与 Python 3.10+ 后，约 3 分钟即可试跑（下载时间因网络而异）。本地检查不需要 LaTeX、API key 或注册账号，默认不发起外部文献查询。联网 AI 宿主自身的数据处理方式需另行确认。

```bash
git clone https://github.com/quzhiii/thesis-skills.git
cd thesis-skills

python run_check_once.py \
  --project-root examples/minimal-latex-project \
  --ruleset university-generic \
  --skip-compile
```

命令会把 JSON 报告写入 `examples/minimal-latex-project/reports/`（包括 `run-summary.json` 和 `readiness-report.json`），不会修改任何论文文件。上一版同一示例曾在 Windows 11 + 干净的 Python 3.11 / 3.13 环境、无 LaTeX 的条件下实测通过；readiness 判定为 `WARN` 是正常业务结果，不是运行失败。分步说明（含 PowerShell 写法）见 [`docs/quickstart.md`](docs/quickstart.md)。

> 对这个内置示例请始终显式传 `--ruleset university-generic`。省略 `--ruleset` 时脚本内置默认值面向清华规则，会把这个通用示例判成 `BLOCK`——这是已知默认值问题，记录在 [`docs/roadmap.md`](docs/roadmap.md)。

---

## 三类人，两个入口

**我用本地 AI Agent。** 从完整源码仓库（Git clone 或解压 GitHub 源码 ZIP）安装三个原生 Skill。Python 安装器已在隔离的 OpenCode/Codex 式用户目录复制三个 Skill；宿主发现和实际调用行为随版本而异。安装前先备份同名自定义 Skill。

```bash
python install_openclaw.py skills --host opencode
# 或：
python install_openclaw.py skills --host codex
```

请在源码目录运行命令并重启或重新加载宿主。保留源码目录，已安装的 Skill 依赖它运行本地检查引擎。Claude、OpenClaw、npx 安装尚未完成本版真实宿主验收。详情与验证范围见 [Skill 安装说明](docs/skills.md)。Python wheel/sdist 只用于 CLI，不包含 Skill 安装器。

安装后可以直接复制下方提示词；也可不安装 Skill，直接让 Agent 调用已克隆的检查脚本：

```text
请使用 thesis-audit Skill，先检查合成示例
<thesis-skills 的本地路径>/examples/minimal-latex-project。
如果没有安装 Skill，直接调用已克隆仓库中的 run_check_once.py，
显式传入 --ruleset university-generic --skip-compile。
不要修改论文文件、向外发送材料或启用外部文献查询。
优先查看生成的 HTML 报告；若没有则查看 run-summary.json 和
citation-integrity-report.md。根据证据、文件及行号说明发现与下一步，
不要将报告当成学校验收结论。
```

**我是 CLI / LaTeX 用户。** 上面那条命令就是你的入口。先在示例上跑通，再把 `--project-root` 指向你自己的 LaTeX 项目。装好 LaTeX 工具链并去掉 `--skip-compile` 后，编译日志诊断会自动加入检查。

**我只用 Word。** 先说清楚边界：Thesis Skills 是面向 LaTeX 工作流的命令行工具。与 Word 相关的部分（从 Word 接入文献、LaTeX→Word 审阅导出、Word 反馈回收）服务于审阅交接，它们**不是** Windows 自动排版，也不会帮你按学校 Word 模板排版。

> **Morgood Format** 是未来独立、可选择的另一款产品；它不属于这个免费开源 CLI，这里的一切功能都不依赖它。

---

## 真实报告长什么样

下面是检查器在仓库自带合成示例上的真实 Markdown 输出（合成输入，不含任何真实论文内容）。

之前 —— `examples/citation-integrity-broken`，故意写坏的参考文献（退出码 1 是业务结果，不是崩溃）：

```text
# Citation Integrity Report

**Status:** BLOCK

## Blocking Issues

- `CI-DUPLICATE-KEY-CONFLICT` ref/refs.bib|ref/refs.bib:9 - Duplicate bibliography key `duplicate2024` appears in multiple entries.
- `CI-LOG-UNDEFINED-CITATION` main.tex:5 - Citation undefined during compilation: missing2024
- `CI-MISSING-KEY` main.tex:5 - Citation key `missing2024` is cited but not found in bibliography files.
```

之后 —— `examples/citation-integrity-clean`，修好后的对照组：

```text
# Citation Integrity Report

**Status:** PASS

## Blocking Issues

- None
```

完整的前后对照页面（含复现这两份报告的原始命令）见 [`site/demo-citation-before-after.html`](site/demo-citation-before-after.html)——纯静态 HTML，浏览器直接打开即可，经批准完成 Pages 更新后，也可打开 [在线预览](https://quzhiii.github.io/thesis-skills/demo-citation-before-after.html)。

边界：Citation Integrity 只做本地一致性检查（缺失/重复/未使用的引用 key、字段警告、编译日志交叉引用）。它不联网查询外部数据库，也从不自动插入或改写引用。

---

## 输入与产物

| 你提供（默认本地引擎，不发起外部查询） | 你得到 |
|---|---|
| 一个 LaTeX 项目（`.tex` + `.bib`） | 确定性的检查报告（JSON / Markdown / CSV）、`PASS / WARN / BLOCK` readiness 判定、本地 HTML 阅读页面 |
| 一份 Word 文献表或一轮 Word 审阅（`.docx`） | 可进 LaTeX 的文献接入、审阅友好的 Word 导出、规范化的反馈回收 |
| 你学校的规则包（3 个 YAML 文件） | 按校校准的检查，外加 lint 和可分享的版本化导出包 |

默认路径只需要 Python 3.10+——不需要账号、不调用付费 API、不上传论文。外部元数据验证（CrossRef / OpenAlex / Semantic Scholar）是显式 opt-in 的 advisory 功能。

---

## 这是什么？

Thesis Skills **不是** AI 写作助手，**不是**论文模板，也**不会**替你生成论文正文。

它是一个**命令行工作流系统**，用来连接很多研究生和科研作者已经在使用的工具：Word、Zotero、EndNote、LaTeX、结构化检查报告、安全修复补丁、审阅交接材料，以及提交前 readiness 检查。

```text
                  ┌───────────────────────────────────────────┐
Zotero / EndNote ─┤                                           ├─→ LaTeX 论文
Word .docx ───────┤              Thesis Skills                ├─→ 审阅用 Word 导出
LaTeX 项目 ───────┤                                           ├─→ 答辩准备材料
                  └───────────────────────────────────────────┘
                                      │
                                      ▼
                 检查报告 → dry-run 修复 → readiness gate
```

目标很简单：把分散、手工、容易出错的论文后期工作，变成一个**可检查、可复现、可审计**的流程。

对重复性后期工作来说，下表的时间节省为工程估算值，不是实测基准：

| 工作流 | 手工基线 | 使用 Thesis Skills | 提速 |
|---|---:|---:|---:|
| 文献接入 | 30-60 分钟 | 2-5 分钟 | **约 10 倍（估算）** |
| Word ↔ LaTeX 审阅交接 | 1-3 小时 | 5-10 分钟 | **约 15 倍（估算）** |
| 确定性格式检查 | 1-3 小时 | 2-5 分钟 | **约 20 倍（估算）** |
| 基于报告的安全修复 | 1-2 小时 | 5-10 分钟 | **约 10 倍（估算）** |
| 提交前 readiness 复核 | 30-60 分钟 | 1-2 分钟 | **约 30 倍（估算）** |
| 答辩前清单整理 | 2-4 小时 | 10-15 分钟 | **约 15 倍（估算）** |

> 上表提速倍数是针对重复性格式和交接工作的工程估算值，不是实测基准，也不构成效果承诺；实际节省取决于具体项目。Thesis Skills 不替代写作、思考、导师判断或学校/期刊规则的最终人工确认。

---

## v3.6.0 有哪些更新

- **三个原生 Agent Skill**：本地论文检查、引用核验与论文审阅交接。
- **更安全的发布包**：CLI 发行包按文件白名单收录，防止附带本机报告；完整仓库源码用于安装 Skill。
- **新手入口**：可复现引用报告前后对照，更清晰的安装和更新说明。

### 保留 v3.5 的能力

- **终稿审计 bounded auto-fix**：新增 final cleanup 残留清除、统计符号规范化、手动锚点插入、未使用文献条目移除四个修复器。所有修复器均为 preview-first，仅应用低风险、可逆编辑。
- **终稿交付工作流**：`33-final-delivery/run_final_delivery.py` 一键编排证据生成、终稿审计检查、可选 bounded 修复和报告 bundle 重建。
- **修复循环集成**：`run_fix_cycle.py` 新增 `final-audit` 和 `all` 模式，支持运行新修复器。
- **报告导航打磨**（v3.4.1）：本地 HTML 报告界面现在更一致地互链 `index`、`final-audit`、`reference-ledger`、`claim-citation`、readiness 和原始 JSON / CSV artifacts。
- **支撑风险信号校准**（v3.4.1）：当 `PASS` reference 已经被更具体的 `possible_topic_mismatch` 标记时，不再重复追加 `possible_overclaim`。
- **V3.4 终稿审计界面** 继续保留：final cleanup、statistical consistency、manual anchor 三个确定性检查，final-audit JSON 聚合，引用审计交付表和静态 HTML 报告界面。
- **本地静态报告 UX**：新增 `reports/index.html`、`reports/final-audit-report.html`、`reports/reference-audit-ledger.html`、`reports/claim-citation-triage.html`，方便阅读，但 JSON / CSV 仍然是 source of truth。
- **V3.3 引用验证加固** 继续保留：final reference set、DOI 候选、URL 验证、可限定范围/可续跑外部验证，以及统一证据流水线 runner `run_evidence_pipeline.py`。

### v3.3 亮点回顾

- **Readiness Gate 集成** 的四层引用证据流水线继续保留，依然可以一键跑完四层引用证据流水线；V3.4 在其上把 final-audit 与本地 HTML 报告界面补齐。

---

## 输出

### 核心工作流

```text
1. 接入          2. 检查            3. 安全修复          4. 放行判断      5. 交接
──────────       ───────────        ─────────────        ─────────       ─────────────
Zotero           引用完整性         预览补丁             通过            导师审阅 Word
EndNote     →    语言规则      →    dry-run 优先   →     警告      →     审阅 TODO
Word/LaTeX       格式结构           显式确认修改         阻断            答辩准备材料
```

### Readiness gate 预览

```text
┌──────────────────────────────────────────────────────────────┐
│ Readiness verdict: WARN（存在警告）                           │
├───────────────────────┬────────┬─────────────────────────────┤
│ 检查维度              │ 状态   │ 含义                        │
├───────────────────────┼────────┼─────────────────────────────┤
│ 引用                  │ PASS   │ 引用 key 全部可解析         │
│ 语言                  │ WARN   │ 仍有 2 条风格警告           │
│ 格式                  │ PASS   │ 标签和交叉引用稳定          │
│ 编译证据              │ WARN   │ demo 模式跳过编译           │
│ Word 导出证据         │ WARN   │ smoke test 不生成该产物     │
│ 审阅闭环证据          │ WARN   │ smoke test 不生成该产物     │
└───────────────────────┴────────┴─────────────────────────────┘

下一步：
1. 查看 reports/check_language-report.json
2. 需要导师审阅交接时，再生成 Word 导出和 review-loop 产物
3. 最终提交前，去掉 --skip-compile 重新运行
```

基础的 `run_check_once.py` 命令会生成这些机器可读 artifacts：

- `reports/check_bib_quality-report.json`
- `reports/check_references-report.json`
- `reports/citation-integrity-report.json`
- `reports/citation-integrity-report.md`
- `reports/citation-issues.csv`
- `reports/check_language-report.json`
- `reports/check_language_deep-report.json`
- `reports/check_format-report.json`
- `reports/check_content-report.json`
- `reports/readiness-report.json`
- `reports/run-summary.json`

可选的 final-audit foundation artifact：

- `reports/final-cleanup-report.json`，由 `23-check-final-cleanup/check_final_cleanup.py` 生成
- `reports/statistical-consistency-report.json`，由 `25-check-statistical-consistency/check_statistical_consistency.py` 生成
- `reports/manual-anchor-report.json`，由 `26-check-manual-anchor/check_manual_anchor.py` 生成
- `reports/final-audit-report.json`，由 `27-final-audit-report/build_final_audit_report.py` 生成
- `reports/reference-audit-ledger.csv`，由 `28-reference-audit-ledger/build_reference_audit_ledger.py` 生成
- `reports/index.html`，由 `29-report-index/build_report_index.py` 生成
- `reports/final-audit-report.html`，由 `30-final-audit-html/build_final_audit_html.py` 生成
- `reports/reference-audit-ledger.html`，由 `31-reference-ledger-html/build_reference_audit_ledger_html.py` 生成
- `reports/claim-citation-triage.html`，由 `32-claim-citation-html/build_claim_citation_html.py` 生成

Bounded auto-fix 模块（preview-first，仅低风险）：

- `23-fix-final-cleanup/fix_final_cleanup.py` — 移除精确过程标记（`TODO`、`FIXME`、`???`、`draft`、`debug`、`\textcolor{blue}`）
- `25-fix-statistical-consistency/fix_statistical_consistency.py` — 当 dominant style 明确时规范化非 dominant 统计符号
- `26-fix-manual-anchor/fix_manual_anchor.py` — 在标记的 `\addcontentsline` 前插入 `\phantomsection`
- `28-fix-reference-audit-ledger/fix_reference_audit_ledger.py` — 移除真正未使用的文献条目（`is_unused_bib_entry=true`、`is_cited_in_tex=false`、`is_final_reference=false`）

终稿交付工作流：

- `33-final-delivery/run_final_delivery.py` — 一键编排证据生成、终稿审计检查、可选 bounded 修复和报告 bundle 重建

可选的 v3.3 evidence pipeline 会生成这些引用证据 artifacts：

- `reports/final-reference-set-report.json`
- `reports/final-reference-set-report.csv`
- `reports/external-verification-report.json`（未跳过外部验证时）
- `reports/missing-doi-candidates.json`（未跳过外部验证时）
- `reports/missing-doi-candidates.csv`（未跳过外部验证时）
- `reports/url-verification-report.json`（未跳过外部验证时）
- `reports/url-verification-flagged.csv`（未跳过外部验证时）
- `reports/hallucination-risk-report.json`
- `reports/high-risk-references.csv`
- `reports/claim-citation-triage-report.json`
- `reports/claim-citation-triage.md`
- `reports/claim-citation-triage.csv`

输出示例和演示流程见 [`docs/examples.md`](docs/examples.md)。

### Citation Integrity 预览

当前 `v3.6.0` 版本线把本地优先的 Citation Integrity 作为提交前引用检查的第一层：

```text
References: BLOCK
- 文中引用 key 在 bibliography 文件中缺失
- 重复 citation key 且 metadata 冲突
- DOI/year 字段警告
- 本地编译日志中的 undefined citation 警告
```

边界：当前 Citation Integrity 只检查本地引用完整性，不会联网查询外部数据库，也不会自动插入或重写参考文献。外部验证、幻觉风险评分和声明-引用支撑分级是后续独立证据层。

### 外部引用验证（v2.0.0）

可选的外部元数据验证层，对每条参考文献查询 **CrossRef**、**OpenAlex** 和 **Semantic Scholar**，输出 `reports/external-verification-report.json`。

适合在你想快速筛查 AI 生成、来源不明、或看起来可疑的参考文献时使用，作为人工终审前的一层真实性检查。

```bash
python 18-verify-references/verify_external_references.py \
  --project-root thesis \
  --ruleset university-generic
```

或通过现有引用检查器加显式标志：

```bash
python 10-check-references/check_references.py \
  --project-root thesis \
  --ruleset university-generic \
  --with-external-verification
```

V2.0 边界：

- 数据源：CrossRef、OpenAlex、Semantic Scholar。
- 不影响 readiness gate 里本地 `references` 的 blocking 逻辑。
- `external_verification` 只是 advisory 维度。
- 暂不包含幻觉风险评分。
- 不自动改写引用。
- 适合做“可疑引用 / AI 幻觉引用”的快速筛查，但不是最终造假判定。
- 网络故障降级为 `UNAVAILABLE`，不会崩溃。

### Final Reference Set + DOI / URL 检查（v3.3.0）

V3.3 把引用验证范围拆成三层：

- `final`：真正进入最终编译参考文献表的 key（来自 `.aux` / `.bbl`）
- `cited`：TeX 源码里 `\cite{}` 出现过的 key
- `all`：活动 `.bib` 文件里的全部条目

final reference set 步骤会写出：

- `reports/final-reference-set-report.json`
- `reports/final-reference-set-report.csv`

外部验证现在支持长项目断点续跑：

```bash
python 18-verify-references/verify_external_references.py \
  --project-root thesis \
  --ruleset university-generic \
  --scope final \
  --resume
```

V3.3 还新增两类 advisory 报告：

- `reports/missing-doi-candidates.json` / `.csv`：缺 DOI 条目的候选 DOI 建议
- `reports/url-verification-report.json` / `reports/url-verification-flagged.csv`：URL 可达性检查

边界：

- 不使用 LLM。
- 不自动把 DOI 写回 `.bib`。
- 不自动替换 URL。
- URL 检查只判断链接是否能解析，不判断文档真伪。

## 使用场景

### 1. 我刚从 Word 转到 LaTeX

```bash
python 00-bib-zotero/sync_from_word.py \
  --project-root thesis \
  --word-file thesis.docx \
  --apply

python run_check_once.py \
  --project-root thesis \
  --ruleset university-generic \
  --skip-compile
```

### 2. 我已经在用 LaTeX，只想检查论文

```bash
python run_check_once.py \
  --project-root thesis \
  --ruleset university-generic

python 16-check-readiness/check_readiness.py \
  --project-root thesis \
  --ruleset university-generic \
  --mode advisor-handoff
```

### 3. 导师需要 Word 版本审稿

```bash
python 02-latex-to-word/migrate_project.py \
  --project-root thesis \
  --output-file thesis-review.docx \
  --profile review-friendly \
  --apply true
```

### 4. 我收到 Word 反馈，需要更新 LaTeX

```bash
python 04-word-review-ingest/feedback_ingest.py \
  --project-root thesis \
  --input review-feedback.json

python 03-latex-review-diff/review_diff.py \
  --project-root thesis
```

### 5. 我要准备答辩了

```bash
python 17-defense-pack/generate_outline.py \
  --project-root thesis \
  --ruleset university-generic

python 17-defense-pack/generate_figure_inventory.py \
  --project-root thesis \
  --ruleset university-generic
```

### 6. 我想筛查 AI 生成或可疑的参考文献

```bash
python 18-verify-references/verify_external_references.py \
  --project-root thesis \
  --ruleset university-generic

python 10-check-references/check_references.py \
  --project-root thesis \
  --ruleset university-generic \
  --with-external-verification
```

适合在你怀疑部分参考文献是 AI 生成、来源不清、或 metadata 不可靠时使用。它会把可疑、弱匹配、无法联网核验的条目标出来，但不会自动改写 bibliography。

如果你还要继续做声明-引用支撑分级，可以进一步运行：

```bash
python 20-check-claim-citation/check_claim_citation.py \
  --project-root thesis \
  --ruleset university-generic
```

它会输出 `reports/claim-citation-triage-report.json`，对声明-引用支撑分级做确定性分层。报告保留原有 `triage_label`，并额外给出 `claim_type`、`support_review_label`、`support_review_reason`、`support_signals`、`risk_signals`、`cluster_keys`、`cluster_risk_summary` 和 `next_actions`，帮助人工判断单条引用或成组引用下一步该核验什么；这些字段不等同于最终真伪判断。如果 `.bib` 中有 title、abstract、keywords，本地词面证据会分别计算这些字段与 claim context 的 token overlap。`possible_topic_mismatch`、`possible_outdated_support`、`possible_overclaim` 等保守风险信号只提示人工复核，不自动判定引用错误。JSON/Markdown 报告也可能包含 advisory `citation_needed_candidates`，用于提示没有引用但像强断言的句子，默认不作为 blocking 结果。

### 7. 我准备提交终稿，需要清理过程痕迹

```bash
python 23-check-final-cleanup/check_final_cleanup.py \
  --project-root thesis \
  --ruleset university-generic
```

输出：`reports/final-cleanup-report.json`。它会扫描 `TODO`、`FIXME`、`???`、`\textcolor{blue}`、`\color{blue}`、`draft`、`debug`、`待修改`、`待核查` 等终稿残留，但只报告定位，不自动删除、不改写正文。当前终稿审计流程可以把这个 JSON artifact 并入 `reports/final-audit-report.json`，再通过 `reports/final-audit-report.html` 和本地报告索引展示。

### 8. 我需要检查统计表达和手工目录锚点

```bash
python 25-check-statistical-consistency/check_statistical_consistency.py \
  --project-root thesis \
  --ruleset university-generic

python 26-check-manual-anchor/check_manual_anchor.py \
  --project-root thesis \
  --ruleset university-generic
```

统计一致性报告输出 `reports/statistical-consistency-report.json`，会先统计当前项目的主流写法，再报告偏离主流的 `p值/P值`、`p=/P=`、`95%CI/95\%CI/95%置信区间`、`Bootstrap/自助法`、`SMD/标准化均数差` 等混用情况。手工锚点报告输出 `reports/manual-anchor-report.json`，会提示 `\addcontentsline` 前可能缺少 `\phantomsection` 的位置。两者都只报告风险，不自动改写统计表达、不改 label、caption、编号、表格、图片或 `\ref{}`。

### 9. 我需要一份终稿审计总报告

```bash
python 27-final-audit-report/build_final_audit_report.py \
  --project-root thesis \
  --ruleset university-generic
```

输出：`reports/final-audit-report.json`。它只聚合已经生成的 JSON evidence，把 final cleanup、statistical consistency、manual anchor、readiness、citation integrity、final reference set、external verification、DOI candidates、URL verification、hallucination risk、claim-citation support 等维度汇总成一个 handoff artifact。它不重新运行检查器、不联网、不修改 `.tex` / `.bib`，也不替代原始 JSON source-of-truth。

### 10. 我需要引用审计表格交付

```bash
python 28-reference-audit-ledger/build_reference_audit_ledger.py \
  --project-root thesis \
  --ruleset university-generic
```

输出：`reports/reference-audit-ledger.csv`。它把本地 citation integrity、final reference set、external verification、DOI candidates、URL verification、hallucination risk 等已有证据合并为表格行，保留每个来源自己的 status。它不修改 `.bib`、不自动插入 DOI、不替换 URL、不联网，也不会把外部数据库 `NO_CANDIDATE` 直接说成假文献。

### 11. 我需要一个本地报告入口页

```bash
python 29-report-index/build_report_index.py \
  --project-root thesis
```

输出：`reports/index.html`。这个页面只作为本地阅读入口，链接已有 JSON / CSV artifacts，并展示 present / missing / unreadable 数量。JSON / CSV 仍然是 source of truth，不需要前端框架或后端服务。

### 12. 我想先看一版终稿审计 HTML 页

```bash
python 30-final-audit-html/build_final_audit_html.py \
  --project-root thesis
```

输出：`reports/final-audit-report.html`。它从 `final-audit-report.json` 生成，展示 overall verdict、KPI、dimension matrix、issues、next actions 和 source links。JSON 仍然是 authoritative source，不会被 HTML 替代。

### 13. 我想先看一版引用审计台账 HTML 页

```bash
python 31-reference-ledger-html/build_reference_audit_ledger_html.py \
  --project-root thesis
```

输出：`reports/reference-audit-ledger.html`。它从 `reference-audit-ledger.csv` 生成，展示 summary stats、按 scope 浏览、按 citation key 浏览，以及完整台账表格。CSV 仍然是 authoritative source，不会被 HTML 替代。

### 14. 我想先看一版声明-引用支撑 HTML 页

```bash
python 32-claim-citation-html/build_claim_citation_html.py \
  --project-root thesis
```

输出：`reports/claim-citation-triage.html`。它从 `claim-citation-triage-report.json` 生成，展示 P0 / P1 / P2 / P3 复核分组、issue-card 风格摘要、citation-needed candidates、uncited references、引用簇复核信息，以及 support/risk signals 和 next actions。页面会在 readiness / references / claim-citation / final-audit 报告界面之间提供 deep links，方便从总览跳到引用台账、声明-引用明细和终稿审计明细。HTML 只是手机窄屏可读的本地 HTML bundle。JSON / CSV 仍然是 source of truth，不会被 HTML 替代，也不改变 Markdown / CSV 输出。

如果你想先看外部元数据层面的风险分值，可先运行 `19-check-hallucination-risk/check_hallucination_risk.py`，查看每条文献的 `hallucination_risk_score`。

更多场景见 [`docs/examples.md`](docs/examples.md)。

---

## 规则包

规则包是 Thesis Skills 最核心的概念之一：它把你学校的格式要求编码成结构化的 YAML 配置，让检查器知道什么算"对"、什么算"错"。

### 内置规则包

```text
90-rules/packs/
 ├── university-generic/        # 通用高校论文启动包（通用示例建议显式选择，宽松）
 ├── journal-generic/           # 通用期刊文章启动包（英文、精简）
 ├── tsinghua-thesis/           # 清华大学硕士/博士学位论文包
 │                              #   已按《研究生学位论文写作指南（202503）》做过首轮校准
 │                              #   中英文混排规则、图表编号、参考文献默认项已按写作指南调整
 └── demo-university-thesis/    # 非清华高校的具体示例包
```

- `university-generic` 是通用论文的宽松启动包，并不代表已验证任何具体高校要求。
- `tsinghua-thesis` 针对清华同学做了专门校准：引用格式按 GB/T 7714、中英混排参照学校写作指南、章节命名匹配中文学位论文惯例。对很多清华论文项目来说，这个包可以直接作为起点使用，但仍建议结合院系模板和本地要求再复核 1 轮。
- `journal-generic` 适合英文期刊投稿场景，关闭了 CJK 特有规则（中英空格、全半角标点等）。

### 规则包内部结构

每个规则包是一个文件夹，包含三个文件：

```
90-rules/packs/your-school/
 ├── pack.yaml      # 包元信息：名称、类型、版本
  ├── rules.yaml     # 规则定义：做什么检查、报什么级别
 └── mappings.yaml  # 文件名/路径映射（如主文件候选名、bib 文件位置）
```

`rules.yaml` 是核心，按维度分为：

| 配置区 | 控制什么 | 示例 |
|---|---|---|
| `project` | 项目结构：主 tex 文件名、章节文件 glob、bib 文件路径 | `main_tex_candidates`、`chapter_globs` |
| `reference` | 引用完整性：缺失 key、孤立条目、重复标题、bib 质量 | `missing_key: error` |
| `language` | 语言规范：中英空格、括号配对、标点风格、弱词检测 | `cjk_latin_spacing`、`bracket_mismatch` |
| `language_deep` | 深层语言：连接词、搭配、推断力度、边界声明 | `inference_overclaim`、`boundary_signpost` |
| `consistency` | 术语一致性：相同概念的不同写法 | `terminology_consistency` |
| `format` | 格式结构：图表清单、编号、交叉引用 | `require_list_of_figures` |
| `content` | 内容完整性：必含章节、摘要关键词数量 | `required_sections` |
| `compile` | 编译诊断：引擎、错误分类、严重度 | `engine_hint: xelatex` |

### 创建你自己的学校规则包

如果你不是清华学生，或者你的学院/期刊有特殊要求，可以基于内置包创建自己的规则包。

**第 1 步：创建包骨架**

```bash
python 90-rules/create_pack.py \
  --pack-id my-university \
  --display-name "我的大学硕士学位论文" \
  --starter university-generic \
  --kind university-thesis
```

这会在 `90-rules/packs/my-university/` 下生成三个文件，内容从 `university-generic` 复制而来作为起点。

**第 2 步：修改项目结构配置**

打开 `rules.yaml`，修改 `project` 部分让它匹配你的论文目录结构：

```yaml
project:
  main_tex_candidates:       # 主文件可能叫这些名字，按优先级排列
    - thesis.tex
    - main.tex
    - 毕业论文.tex
  chapter_globs:             # 章节文件在哪里、叫什么模式
    - chapters/*.tex
  bibliography_files:        # bib 文件路径
    - ref/refs.bib
```

**第 3 步：按学校要求调整规则**

对照你学校的学位论文写作指南，逐条决定：

- **要开的规则**：你的学校规范里明确要求、且 checker 能自动检测的（如引用 key 缺失、图表编号格式）
- **要降级的规则**：学校规范没有强制要求的，把 `severity` 从 `warning` 改成 `info`（如中英空格）
- **要关的规则**：明显不适用于你们学校或学科的，设 `enabled: false`（如英文投稿不需要 CJK 规则）

一个常见的调整示例——把中英空格从强警告降为信息提示：

```yaml
# 修改前
cjk_latin_spacing:
  enabled: true
  severity: warning

# 修改后（学校指南没规定中英空格）
cjk_latin_spacing:
  enabled: true
  severity: info
```

**第 4 步：更新 content 要求的章节名**

如果你的论文章节不是英文 IMRaD 结构，记得同步修改：

```yaml
content:
  required_sections:
    - 绪论
    - 文献综述
    - 研究方法
    - 结论
```

**第 5 步：使用自定义包运行检查**

```bash
python run_check_once.py \
  --project-root thesis \
  --ruleset my-university \
  --skip-compile
```

**第 6 步：验证并迭代**

运行后查看 `reports/` 下的 JSON 报告。如果发现：
- **某类误报过多** → 降低该规则的 severity 或禁用
- **某类真实问题没检测到** → 检查规则是否已启用、severity 是否过低
- **项目发现失败** → 调整 `main_tex_candidates` 或 `chapter_globs`

修改 → 重新运行 → 查看报告，通常 1-2 轮就能校准到位。

**第 7 步：导出交接包**

规则包通过 lint 后，可以导出一个最小版本化导出包，方便交给别人或带到另一个环境：

```bash
python 90-rules/export_pack.py \
  --pack-path 90-rules/packs/my-university \
  --output dist/my-university.zip
```

这会生成一个经过 lint 的 ZIP 规则包。ZIP 内的 `manifest.json` 会记录规则包元数据和 lint scorecard 摘要。当前仍然没有正式 registry 或发布命令。

> **给非清华同学的建议**：如果你希望我们宣传你的学校规则包，欢迎提 PR 把校准好的规则包放到 `90-rules/packs/` 下。这样后来的同学就不需要从零开始。

---

## 平台兼容及实测范围

- 面向 Windows、macOS 和 Linux 上的 Python 3.10+。
- 已有上一版 Windows CLI 试跑与候选版 Linux 云端测试；macOS 实机和全量真实宿主端到端测试待完成。
- `--skip-compile` demo 不需要 LaTeX；需要编译日志诊断时再去掉 `--skip-compile`

---

## 边界

| Thesis Skills 是 | Thesis Skills 不是 |
|---|---|
| Word、Zotero、EndNote 和 LaTeX 之间的工作流桥梁 | 论文模板或文档类 |
| 面向格式与结构规则的确定性检查器 | 会生成论文正文的 AI 写作助手 |
| 基于报告和 dry-run 预览的修复流程 | Grammarly 或其他润色工具的替代品 |
| 提交前 readiness gate | 自动生成最终答辩 PPT 的工具 |
| 可通过学校/期刊规则包扩展 | 已经覆盖所有学校或期刊规则的保证 |
| CLI-first、artifact 可审计的本地流程 | GUI 或 Web 编辑器 |

---

## 文档

| 文档 | 用途 |
|---|---|
| [`docs/quickstart.md`](docs/quickstart.md) | 最小安装和首次检查运行 |
| [`docs/tutorials/`](docs/tutorials/) | 分步教程：真实命令 + 报告证据 |
| [`docs/examples.md`](docs/examples.md) | 输出预览和场景示例 |
| [`docs/modules.md`](docs/modules.md) | 从 README 拆出的完整模块参考 |
| [`docs/architecture.md`](docs/architecture.md) | 工作流与模块架构 |
| [`docs/getting-started-zh.md`](docs/getting-started-zh.md) | 中文新手完整教程 |
| [`CHANGELOG.md`](CHANGELOG.md) | 版本历史 |

---

## 教程

每个教程只使用仓库自带的合成示例，展示原始命令、生成的报告证据，并明确说明人工复核从哪里接管：

1. **提交前引用完整性检查**——声明你的输入文件、找出缺失/重复的引用 key、读懂 JSON / Markdown / CSV 报告，并了解检查器刻意不做的事：[`docs/tutorials/tutorial-01-citation-check.md`](docs/tutorials/tutorial-01-citation-check.md)
2. *论文终检走查*——规划中；先在[教程索引](docs/tutorials/)里占位。
3. *导师返修轮次*——规划中；先在[教程索引](docs/tutorials/)里占位。

---

## 反馈问题与参与贡献

Issue 模板只收集维护者需要的信息，不含任何隐私内容：

- [安装失败](https://github.com/quzhiii/thesis-skills/issues/new?template=install-failure.yml)——版本、环境与脱敏后的错误输出
- [规则缺失](https://github.com/quzhiii/thesis-skills/issues/new?template=missing-rule-pack.yml)——学校、学位、指南版本与公开链接
- [误报](https://github.com/quzhiii/thesis-skills/issues/new?template=false-positive.yml)——合成的最小复现

请不要在 Issue 里粘贴论文正文、账号日志或个人数据；仓库自带的合成示例足以复现几乎全部检查行为。贡献规则与提 PR 前的测试清单见 [`CONTRIBUTING.md`](CONTRIBUTING.md)。

---

## 历史迭代记录

以下记录开发版本演进，已实际发布的产物以 GitHub Releases 为准。

- `v3.6.0`：原生 Agent Skill、CLI 文件白名单和合成演示入口。
- `v3.5.0`：有限自动修复与最终交付流程。

- `v3.4.1`：打磨跨报告 HTML 导航，并校准重复的声明-引用支撑风险信号。
- `v3.4.0`：加入终稿审计报告界面、引用审计 HTML 台账，以及保守的声明-引用支撑风险信号。
- `v3.3.0`：加入 final reference set、可续跑外部验证、DOI 候选建议和 URL 验证。
- `v3.2.0`：将幻觉风险评分和声明-引用分级接入 readiness gate，新增统一证据流水线 runner。
- `v3.1.0`：加入声明-引用支撑分级、`claim-citation-triage-report.json`、确定性分级评分，以及三个 demo 项目。
- `v3.0.0`：加入幻觉风险评分、`hallucination-risk-report.json`、`high-risk-references.csv`、中文文献 `UNSUPPORTED` 处理，以及三个 demo 项目。
- `v2.0.0`：加入 CrossRef / OpenAlex / Semantic Scholar 外部验证、候选合并，以及 `external_verification` advisory。
- `v1.0.0`：把公开工作流叙事稳定下来，让 README、roadmap、站点、示例和代码路径一致。
- `v1.1.0`：加入本地优先的 Citation Integrity 引擎，并接入 readiness gate。
- `v1.2.0`：加入 Citation Integrity 的 Markdown/CSV 输出、clean/broken demo，以及公开版本线对齐。
- 更完整的变更记录见 [`CHANGELOG.md`](CHANGELOG.md)。

---

## 如何同步后续更新

Git clone 或 ZIP 都不会自动更新。Git 仓库先执行只读状态检查和获取远端引用：

```bash
git status --short
git branch --show-current
git fetch origin
git log --oneline --left-right HEAD...origin/main
```

确认位于干净的本地 main、没有本地独有提交后，才执行 `git merge --ff-only origin/main`；也可以继续使用已验证的发布 tag。如果有未提交修改、处于 detached HEAD、领先或分叉，先暂停更新，备份文件与本地提交，审阅后再整合；另建干净 clone 也是安全选择。不要强推、丢弃本地工作或覆盖旧目录。

用 ZIP 的用户应将新完整源码 ZIP 解压到另一目录，保留旧版本并试跑示例。原生 Skill 用户在新源码通过核验后重新运行同一安装命令，并重新加载宿主。安装器会替换同名 Skill 目录，先备份自定义内容。参见 [Skill 安装说明](docs/skills.md)。

---

## 模块参考

长模块表已移动到 [`docs/modules.md`](docs/modules.md)，让 README 聚焦产品工作流。

---

## 模板推荐

Thesis Skills 不是 LaTeX 论文模板，它适合搭配成熟模板和学校特定文档类一起使用。

| 机构 | 模板仓库 |
|---|---|
| 清华大学 | [tuna/thuthesis](https://github.com/tuna/thuthesis) |
| 上海交通大学 | [sjtug/SJTUThesis](https://github.com/sjtug/SJTUThesis) |
| 中国科学技术大学 | [ustctug/ustcthesis](https://github.com/ustctug/ustcthesis) |
| 北京大学 | [CasperVector/pkuthss](https://github.com/CasperVector/pkuthss) |
| Stanford University | [dcroote/stanford-thesis-example](https://github.com/dcroote/stanford-thesis-example) |
| University of Cambridge | [cambridge/thesis](https://github.com/cambridge/thesis) |

---

## 致谢

特别感谢 [tuna/thuthesis](https://github.com/tuna/thuthesis) 以及其他开源论文模板项目。这些项目让高质量 LaTeX 论文写作更容易，也启发了 Thesis Skills 的工作流设计。

---

## 许可证

MIT License
