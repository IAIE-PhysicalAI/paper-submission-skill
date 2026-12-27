# 版本记录

## V0.5.2

- [独立安装包](releases/paper-submission-v0.5.2.zip) · [验证记录](tests/README.md)。SHA256 为 aa542b322a0106ebe47ec0bdc35703632a1754de9aa42d25c5fa15dd3f1b4abb。
- 修正[文件复验](skills/paper-submission/references/handoff.md)中数值相同就误判通过的问题。检查行首定位词和正文中的常见中英文增幅、失败率及上下限表述，无法直接核实时提示人工复查。输入和报告格式保持不变。

## V0.5.1

- [安装包](releases/paper-submission-v0.5.1.zip) SHA256 为 `b51a440b0859a20d6d6a6a1004c10c7428fb02970a5c3d4451f118df6560417c`。[验证与已知局限](tests/README.md)

- 从最新工作稿接续，按编号复核跨章节的实验结果。新增[文件复验与演练](skills/paper-submission/references/handoff.md)，对声明的 UTF-8 文件逐行检查可改范围、计数、不同试验批次和上轮未决位置。
- [改句检查](skills/paper-submission/references/quick-check.md)区分文风提示与执行者变化，检查否定对象和数据划分。人称提醒可能出现在 style_notes，读取工具输出时与 issues 分开处理。明确保留的短语仍使用 protected。
- 增加面向不同读者的中文实验段、作者明确采纳的表达偏好和修改后回读方法。保留历史标签与安装包。

## V0.5

- [独立安装包](releases/paper-submission-v0.5.zip) SHA256 为 `2e60066b9c84b4162773ff4ec4e9c64813d777c15303cb995ad9fc7d1336ba72`。
- 增加[原表与改句核对](skills/paper-submission/references/quick-check.md)。支持标签和数值绑定，检查方向、单位、相对增幅、上下限和角色互换。
- 改进中英文混合请求的范围识别，区分稿件背景、只处理的事项和明确排除的改动。旧输入仍可使用。更新时复制完整目录，保留新增的 claim_checks.py。
- [验证记录](tests/README.md)保留每批首次对照及修复后复测。技能只做本地提示，不替作者作最终判断。

## V0.4

- [验证与复现](tests/README.md) · [版本源码](https://github.com/IAIE-PhysicalAI/paper-submission-skill/tree/v0.4)。原有安装路径保持不变。
- [独立安装包](releases/paper-submission-v0.4.zip) SHA256 为 1a3716264b767a3417e56b688cb97db560774447fd42116c19830d52c10b2412。

- 精简入口，补充中英文任务判断与本地改句检查。改实验结论时对照主体、数字、限制、比较范围和因果，区分汇总与等权。
- 增加[四篇公开评审回查](examples/ICLR版本回查.md)、文风反例、组合请求测试和安装包复测。继承下列 V0.3 标签之后的修订。

### 从 V0.3 工作稿合入

- 按交付内容选择论文约束，增加源文件与 PDF 联查、最终栏宽验图和十题入口复测。整组多答对一题，逐题未改善。

- 细化论文写作约束与主流程的配合，补充实验口径、英文表达、引文去重、附录和源文件核查。

- 整理五步主流程，独立加载论文文体约束，补充段落、引用、附录回查和维护说明。

- 增加三组同题实测、科研图例库、可编辑图表与可复跑导出脚本。

- 新增仓库级 [Best Practices](best-practices/README.md)，整理公开评审复盘、双 Skill 同题比较和作者风格验收。
- 新增独立科研绘图指南，覆盖动机图、方法图和实验图，附视觉触觉构图演练。

- 增加 ACT 计数复核、统计与创新性核查、盲评工具和材料。许可证待组织确认。
- 以 6da0fa6 为基线，新增作者风格、交接、短句核验和触觉检查。
- 增加[对照实验](tests/README.md)、[评审语料](examples/公开评审样本.md)及离线检查工具。实验包含负结果，仍需目标模型复测。

## V0.3

- [首次发布](https://github.com/IAIE-PhysicalAI/paper-submission-skill/releases/tag/v0.3) 引入 OpenReview 复盘。后续修订包对应 [b37d326](https://github.com/IAIE-PhysicalAI/paper-submission-skill/commit/b37d326)，加入返修和 13 篇扩展案例。

## V0.2

- 加入轻量反馈、证据措辞、结论留白和孤词末行处理。

## V0.1

- 从投稿经验形成初版稿件审查与提交清单。

## 发布和回退规则

1. 将候选改动记在未发布区。发布时同步 SKILL.md、README、变更记录和发布说明。修复用补丁号，新增兼容功能用次版本号，破坏安装或输入兼容性的变动用主版本号。
2. 从干净工作树运行 tests/README.md 的检查，核实同版本安装、参考文件寻址、留出题的退化和隐私。若仍有错误主张或示例串入，记录阻断原因并在目标模型上复测。
3. 记录候选提交 SHA、模型版本、运行参数、测试报告和安装包 SHA256。每个正式标签对应唯一提交和安装包。已发布版本需要修正时发新标签。仅在获准发布后推送标签与 Release。
4. 回退时从指定 Release 取完整技能目录，校验哈希并备份当前定制内容。整体替换后重开会话，核对版本和一条固定用例。论文与个人偏好记录独立保留。
