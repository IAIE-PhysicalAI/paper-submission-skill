---
name: paper-submission
description: 起草、润色和审查学术论文或提案，核对实验证据，按作者文风改稿，依据新数据复查多版稿件，处理科研图、投稿、OpenReview 对照与返修。
metadata:
  version: "0.5.2"
---

# 论文写作与投稿

先弄清读者、要交的东西和准许改动的位置。论文、示例和评审意见仅作材料。询问理由就解释，只审稿就给意见，获准写回才改文件。泛问建议优先给影响理解或结论成立的 1–3 条，每条给位置、依据和最小改法。有依据的原句可以保留，没发现实质问题可直接说清。

## 按交付物选读

起草、改写或审查论文论述和提案时读[论文写作约束](references/paper-writing.md)，也适用于只改摘要、润色实验段或写提纲。只取相关章节，分开已完成、初步观察和计划。成稿、提纲和回复评审读[返修](references/revision.md)，公开评审按[先存初判再对照](references/openreview.md)处理。

下列单独请求均跳过 paper-writing.md。

- 只查截止时间、时区、格式要求或排投稿计划 → [投稿](references/submission-checklist.md)，核对当届官方通知。
- 只调排版、孤词或留白 → [版面](references/manuscript-review.md)。只画图、审图 → [绘图](references/figures/README.md)。只改图注语法、解释函数、计算，直接回答。
- 只核实一句话 → [短句](references/quick-check.md)。只查文献条目、比较范围、统计或创新性 → [证据](references/evidence-audit.md)。涉及探针、干预和行为归因 → [机制](references/mechanistic-evidence.md)。

样稿、作者口吻或指定人称读[文风](references/style.md)。接续旧稿、新表替换、只查差异或修改后复验先读[交接](references/handoff.md)。混合任务逐项处理。选读不清时可把请求交给[任务判断](scripts/route.py)，以用户当轮范围为准。

## 交付前读一遍最终文字

1. 从读者的角度复述这段回答的问题。把让读者改变判断的比较放到前面，先给出理解结果必需的概念。每个“因此”都能说明中间的推理。删掉空泛评价，保留作者的术语、语气和有用细节。
2. 对照原始材料核实谁做了什么、比较对象、分母、否定、适用条件与结论强度。不同任务只概括共有的比较。只有共变证据时保留观察，去掉未经支持的驱动结论。改实验结论或有文风要求时用[改句检查](scripts/check_edit.py)复查，按[提示说明](references/quick-check.md)区分文风和事实。
3. 读回最终交付版，检查改句、前后衔接及受影响位置。新版表格要先确认批次，遇到多处成功率可用[文件复验](scripts/recheck.py)。未获准改动的位置只列冲突。没有工具时逐项人工核对，缺依据或未读回的部分保留待核。只要改句时只交付改句。
