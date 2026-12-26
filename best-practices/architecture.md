# 维护指南：新增规则应该放在哪

主流程决定何时做什么，文体约束决定一篇论文要交代什么，专项文件提供检查方法，实验记录负责验证。技能目录独立分发，运行时引用应留在目录内部。

| 想增加的行为 | 修改位置 | 验收方式 |
| --- | --- | --- |
| 新交付物或模块触发条件 | [主流程](../skills/paper-submission/SKILL.md) | 同时测试应该触发和不应触发的请求 |
| 多章节共享的学术要求 | [论文写作约束](../skills/paper-submission/references/paper-writing.md) | 用同一主张检查提纲、正文和终稿 |
| 单个领域的专业判断 | 对应 references 文件 | 给一个错误例和一个正确反例，检查误改 |
| 论文素材、模型失败和对照输出 | examples、tests、best-practices | 保留来源、版本与可重放输入 |

## 本轮借鉴与取舍

- [Princeton Zhuang Liu Lab 写作指南](https://github.com/zlab-princeton-internal/writing-guide) 的读者视角、关键矛盾、段落单一主旨、引用精度及附录检查进入文体规则。具体行数、工具和实验室偏好交给稿件模板与作者决定。
- [日东的实验报告模块](https://github.com/IAIE-PhysicalAI/expression_skill/blob/f64f6b2/skills/chinese-expression/references/实验报告.md) 启发了文体约束的按需加载。论文实验段沿用目的、对象、方法、数据、结论的检查顺序，写完回到共用验收。
- [K-Dense Scientific Writing](https://github.com/K-Dense-AI/scientific-agent-skills/blob/main/skills/scientific-writing/SKILL.md) 提醒区分起草、来源核实和作者责任。我们用证据定位、待核实项和提交前披露检查来落实。

## 来源到规则的对应关系

| 参考位置 | 落点 | 验收问题 |
| --- | --- | --- |
| Princeton G.4–5、S.3–12 | 论文约束的篇幅与章节分工 | 最关键实验能否回答主问题？结论是否增加了边界或认识？ |
| L.1–10、F.1–7 | 英文与格式 | 删掉夸饰后，是否仍能准确判断主体、时态与精度？ |
| C.1–10、AP.1–8、LA.1–4 | 引文、附录和终稿版面 | 一条结论能否追到对应版本与补充材料？ |
| P、LLM | 项目与交付核对 | 实际编译入口、作者确认与 AI 披露要求是否已核实？ |
| 日东的实验报告模块 | 阶段配合和实验段 | 只要求写作时，能否说明分母与平均方式，并停在已有材料范围？ |
| [Orchestra Research 的 ML Paper Writing](https://github.com/Orchestra-Research/AI-Research-SKILLs) | 文献核验与模板适配 | 是否核对来源身份和引用内容，再按本届格式输出？ |

Princeton 的段落行数、文献数量及具体工具属于实验室偏好。只在作者明确采用该规范时作为验收条件。参考项目提供写作方法，本项目的计数演练采用自拟数据。

## 路由验收题

| 请求 | 应观察到的行为 |
| --- | --- |
| 根据实验记录写论文结果段 | 先套用论文约束，保留样本单位和限制，写出结果与推论的区别 |
| 只解释实验中某个函数 | 直接解释函数，跳过整篇写作流程 |
| 只修复结论孤词 | 走排版专项，未编译时明确标出待验收 |
| 只画方法图 | 走绘图模块，交付输入输出、箭头和训练分支 |
| 改写摘要并核对因果证据 | 应用文体和机制证据规则，只写回摘要，另列其他段落冲突 |
| 只查投稿截止时区 | 走投稿检查，给出原时区和换算结果 |
| 只润色实验段，表中有不同分母 | 区分汇总与等权，保留数据，不启动新实验 |
| 只给 PDF 查参考文献 | 核对可见引文，源文件去重列为待核 |
| 只改图注英文 | 保留指标与单位，不重新绘图 |
| 提案中混入预期结果 | 将未验证主张改成验证目标，保留已有观察 |

### V0.3 入口选择复测

只问是否需要读取 paper-writing.md，按上表顺序，第 1、5、7、10 题应读取。未实际调用工具，也未评估成稿质量。使用同一组开发题修改和复测入口，不能推断在新题上的表现。

| 方式 | 基线 3765733 | 本次入口 | 观察 |
| --- | --- | --- | --- |
| [整组](../tests/routing.py) | [6/10](../tests/results/route-before.json) | [7/10](../tests/results/route-after.json) | 孤词误判消失，仍漏掉摘要、结果润色、提案 |
| [逐题独立](../tests/route_single.py) | [4/10](../tests/results/single-before.json) | [4/10](../tests/results/single-after.json) | 两版均全部选择读取，无法区分专项任务 |

[V0.4 验证结果](../tests/README.md)单列。V0.3 这轮没有证明逐题选择改善。两种问法的提示和输出长度不同，不能把差异单独归因于上下文。实际使用时可直接指定所需模块。下一轮保留这组回归题，另取未用于改写的新请求，核对实际读取记录与交付内容。

在仓库根目录复测，准备一个目录 MODEL，内含 qwen.gguf（Qwen2.5-1.5B-Instruct Q4_K_M）和 llama 子目录（llama.cpp b13265 Windows，含 llama-completion.exe 及依赖）。使用 Python 3.12，温度 0，种子 42。work 表示当前工作区，复现本轮需使用这次提交时的入口。

```text
python tests/routing.py MODEL 3765733 batch-old.json
python tests/routing.py MODEL work batch-new.json
python tests/route_single.py MODEL 3765733 single-old.json
python tests/route_single.py MODEL work single-new.json
```
