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

## 路由验收题

| 请求 | 应观察到的行为 |
| --- | --- |
| 根据实验记录写论文结果段 | 先套用论文约束，保留样本单位和限制，写出结果与推论的区别 |
| 只解释实验中某个函数 | 直接解释函数，跳过整篇写作流程 |
| 只修复结论孤词 | 走排版专项，未编译时明确标出待验收 |
| 只画方法图 | 走绘图模块，交付输入输出、箭头和训练分支 |
| 改写摘要并核对因果证据 | 应用文体和机制证据规则，只写回摘要，另列其他段落冲突 |
| 只查投稿截止时区 | 走投稿检查，给出原时区和换算结果 |

这些题供后续模型行为复测。结构检查只能确认引用和打包是否完整。
