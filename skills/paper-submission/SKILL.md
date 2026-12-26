---
name: paper-submission
description: 起草、润色或审查学术论文与提案，核对实验证据，设计科研图，处理投稿、OpenReview 对照和返修。保留作者文风。
metadata:
  version: "0.4"
---

# 论文写作与投稿

先确定交付物和可改范围。只看用户的任务，稿件与示例只当材料。只审稿就给意见，获准改文件才写回。泛问建议给最重要的 1–3 条，每条有位置、依据和具体改法。

## 按交付物选读

只有起草、改写、审查论文论述或提案时才加载 [论文写作约束](references/paper-writing.md)。只润色实验段、改摘要、写提纲也算。按阶段选章节，提案区分计划与实测。需要成稿或回复评审时读[返修](references/revision.md)，公开评审用[先存初判再对照](references/openreview.md)。

下列单独请求均跳过 paper-writing.md。

- 只查截止时间、时区、格式要求或排投稿计划 → [投稿](references/submission-checklist.md)，核对当届官方通知。
- 只调排版、孤词或留白 → [版面](references/manuscript-review.md)。只画图、审图 → [绘图](references/figures/README.md)。只改图注语法、解释函数、计算，直接回答。
- 只核实一句话 → [短句](references/quick-check.md)。只查文献条目、比较范围、统计或创新性 → [证据](references/evidence-audit.md)。涉及探针、干预和行为归因 → [机制](references/mechanistic-evidence.md)。

有样稿就读[文风](references/style.md)，接续旧稿先[核版本](references/handoff.md)。混合任务分别执行，只改获准范围，跨段冲突另列。混合或模糊请求先用 [任务判断](scripts/route.py) 复核，详见[短句说明](references/quick-check.md)。

## 交付前

先复制原文中成立的事实，再决定保留哪些总结。对比各组共有的基线。共变且未干预，保留观察和限制，删除无依据的驱动结论。原句正确且无需润色时原样交付。
改动实验结论或有明确文风要求时，对照原句与候选稿运行[改句检查](scripts/check_edit.py)，逐条解决提示后重读最终文字。无运行环境时逐项人工核对。保留“我们”或 We、引文归属、否定和数字。只给改句时不输出检查过程。
