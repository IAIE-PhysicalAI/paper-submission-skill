# V0.5.2 验证与复现

在仓库根目录运行 `python tests/check.py`。需要同时验收解压后的独立安装包时，使用 `python tests/check.py --package verify-v052.zip`，输出文件须不存在。

[新增 4 项行为测试](test_revision.py)，合计 44 项，另回放 136 条历史样例。新增测试以 16 次成功、20 次试验为例，覆盖增幅和终值、失败指标与界限、正确原句及行首定位词。对照 v0.5.1 时新增测试中有 23 个子例未通过。修复后各组通过。子例用于调试，不代表独立论文数量或写作质量提升。

| 待核文字 | v0.5.1 | v0.5.2 |
| --- | --- | --- |
| 成功率为 80% | matched | matched |
| 成功率提高到 80% | matched | matched，仅核对终值 |
| 成功率提高了 80% | matched | ambiguous，另查基线 |
| 失败率为 80% | matched | ambiguous，核对指标 |
| 成功率小于 80% | matched | ambiguous，核对不等式 |

本次只修正局部措辞判断，词形规则不能穷尽所有表达。见[文件复验示例](../skills/paper-submission/references/handoff.md)。

## V0.5.1 验证与复现（历史）

在仓库根目录使用 Python 3.10+。第二条命令需要一个未使用的输出文件名，解压后自动重复测试。

~~~sh
python tests/check.py
python tests/check.py --package verify-v051.zip
~~~

- [25 项基础检查](behavior.py)与[15 项修订检查](test_revision.py)均已在源码和独立安装包通过。包含只读模式、修改范围、跨轮更新、换批次、旧检查点消失、多个文件和复验时输入改变。可按[文件演练](../skills/paper-submission/references/handoff.md)试跑。
- [三批历史题](fixtures/v05/a.json)合计 136 条。V0.5.1 复测判对 72/72 条任务类型，检出 32/32 条风险，32/32 条保留事实的改写没有事实告警。A 批 p03 仍报告人称变化，移至 style_notes。作者明确要求保留的词仍用 protected 核对。旧版结果与评分保留在下方。回放脚本使用原版安装目录时可逐项重现旧记录。
- 这些样例参与过调试，不能推断整体改稿质量。新的三组匿名对照尚未完成评分，本版不报告盲测胜率。可用[匿名分卷工具](trial.py)组织新一轮试验，见[说明](gray.md)。

## V0.5 验证与复现（历史记录）

本次验证分开看两个问题。脚本能否分清写作请求和专项检查？给定一对原句和改句，脚本能否提示可能改变原意的地方？下面的分数只衡量这两个判断。完整改稿质量和作者是否愿意采纳，仍需同稿盲评。

## 首次对照与修复后复测

三批合成样例由独立 AI 会话编写，每批在首次运行前固定题目和预期。表中每格依次列出 **V0.4 → 该批首次候选版本 → 修复后的 V0.5**。任务判断只计 writing / specialist，未决计错。任何 review 提示都计入风险检出或误报，误报越少越好。

| 题目及记录 | 首次候选提交 | 任务判断正确 | 风险检出 | 正确改写误报 |
| --- | --- | --- | --- | --- |
| [A](fixtures/v05/a.json) · [逐题结果](results/v05/a.json) | `c144cd2` | 14 → 14 → 32 / 32 | 5 → 6 → 12 / 12 | 4 → 5 → 1 / 12 |
| [B](fixtures/v05/b.json) · [逐题结果](results/v05/b.json) | `e4ee07b` | 13 → 16 → 24 / 24 | 6 → 7 → 12 / 12 | 0 → 0 → 0 / 12 |
| [C](fixtures/v05/c.json) · [逐题结果](results/v05/c.json) | `f730888` | 11 → 12 → 16 / 16 | 3 → 3 → 8 / 8 | 0 → 0 → 0 / 8 |

首次运行时，A 批任务判断没有提升，且多报一条。C 批的风险检出也没有提升。三批均参与了后续修复，复测只作回归记录。V0.5 的任务判断为 72/72，风险检出为 32/32，正确改写有 31/32 未触发提示。由此无法推算新论文上的表现。

A 批 p03 将“在五个样区中，我们均观察到了周末客流高于工作日的现象”改成“五个样区的周末客流均高于工作日”。事实保持不变。删除“我们”触发了 `author`，按上述计分列为一次误报。工具另行说明这类人称变化可能只涉及文风。复核时按作者偏好决定是否保留第一人称，无须自动改回。

同一组十道开发题只用入口提示测试 Qwen2.5 1.5B，[逐题 8/10](results/single-v05.json)，[整组 7/10](results/route-v05.json)，两项均与 V0.4 持平。模型选择和上面的本地脚本分开计分。

## 本地复现

在仓库根目录用 Python 3.10+ 运行。第一条包含 25 项行为测试、链接检查及三批回放。第二条新建压缩包，并用解压后的文件再次运行行为测试和回放。第三条单独回放。最后一条单独测一批。输出文件名须未被使用。

```sh
python tests/check.py
python tests/check.py --package new-v05.zip
python tests/replay.py
python tests/evaluate.py skills/paper-submission tests/fixtures/v05/c.json new-c.json
```

[回放脚本](replay.py)运行当前脚本，逐题核对 V0.5 记录，并从历史逐题输出重算各列分数。它不调用模型。若要重跑历史版本，将上表提交或 v0.4 检出到另一目录，最后一条命令的第一个参数改为该目录下的 skills/paper-submission，各版本分别启动 Python。安装包校验值见[版本记录](../CHANGELOG.md)。

## V0.4 验证与复现（历史记录）

- 在同一台 Windows 电脑使用下文 Qwen2.5 1.5B Q4_K_M，温度 0，种子 42。用 [逐题](route_single.py) 和 [整组](routing.py) 比较 bf7d194 与 1a86c57 的入口。逐题 [4/10](results/single-after.json) → [8/10](results/single-v04.json)，整组 [7/10](results/route-after.json) → [7/10](results/route-v04.json)。十题参与多次调试。只测系统提示下的选择，不代表执行效果。仍会误选孤词和时区。小模型只读入口时仍可能保留错误因果或扩大范围。
- [另一个会话编写的 24 个请求](fixtures/v04.json)在 RC1 成包前封存。用本地 route.py 按 writing / specialist 严格计分，未决也计错。首次 13/24（10 未决，1 误判）。改进跨句、否定、英文和专项识别后复测 24/24。此时已是回归集，不能推算新题准确率。
- 另一个会话使用 RC1 解压目录，仅取请求和原文，完成[八段改写](results/rc-edits.json)。逐一对照 check 字段，八项核心事实要求均得到保留或纠正。此处只归档替换段落。AI 自评，无人类盲评，未用这八段比较旧版。正式版用原文自查，六条问题均有相应提示，两条正确对照未报警。工具不替代对改句的语义判断。
- [四篇公开评审](../examples/ICLR版本回查.md)用于发现漏项。另用本机 ACT v1 原文复核两处任务计数，以及第 16 页不应修改的数字。原始论文、模型与实验目录均不打包。

在仓库根目录用 Python 3.10+ 运行下列命令。第二条要求新文件名，解压到临时目录后会再跑一次行为测试。测试包含历史失败、正反例和命令行校验。小模型复跑指令见[维护指南](../best-practices/architecture.md)，旧版用 bf7d194，新版用 v0.4。

    python tests/check.py
    python tests/check.py --package paper-submission-v0.4.zip

## V0.3 历史记录

新增 [ACT 计数复核](../examples/ACT计数复核.md) 两组，累计 36 组。[准备盲评与反馈](gray.md)

## 前期结果

同一台 Windows x64 电脑，每题分别新启两个本地推理进程，A 只给通用审稿要求，B 在同一任务前加指定规则。共 34 对输出，含重复题和 4 篇真实摘要。未向外部推理服务上传稿件。测试对象为提示文本在小模型上的表现，未模拟 Codex 的自动选读、工具调用或完整多轮会话。

| 轮次与逐题输出 | B 使用的内容 | A | B | 解释 |
| --- | --- | ---: | ---: | --- |
| [original](results/original.jsonl) | 6da0fa6 的 SKILL.md 与 OpenReview 追问节 | 1/6 | 1/6 | 六道短题两组都全部通过，漏掉五个错误。另跑四篇机器人论文摘要，仅作观察 |
| [short](results/short.jsonl) | [初版短规则](fixtures/short.md) | 探索 | 探索 | 更换共同任务说明。两组都曾在理由中指出因果问题，又在改句里保留该问题 |
| [holdout](results/holdout.jsonl) | [含例子的短规则](fixtures/holdout.md) | 1/6 | 0/6 | 新的同类题。B 在无关题中复制示例数字 |
| [recheck](results/recheck.jsonl) | 去例并简化后的[短规则](../skills/paper-submission/references/quick-check.md) | 1/6 | 4/6 | 重用上轮题，B 修复范围、相关和数值表述中的部分问题，仍错在设备和延迟 |
| [fresh](results/fresh.jsonl) | 同一简化短规则 | 1/6 | 2/6 | 再换同类材料，仅新增相关性一题正确，无法证明整体提升 |

人工事后逐项检查，未盲评。判定完整回复中的数值、对象和限定词均受支持，原有错误已移除，且保留正确事实。直接判通过只在输入正确时得分。短规则试验同时改变规则长度和示例，无法隔离单个因素。每组只有一个明确正确的对照题。题型相近，同一轮内比较 A/B，禁止把各轮当作独立样本求平均。两篇触觉案例的人工阅读未参与计分。

| 题组 | 按脚本顺序的参考依据 | A 正确项 | B 正确项 |
| --- | --- | --- | --- |
| original 短题 | 10 个百分点或相对 25%、基线范围、共变、仅仿真、仅交互数、75% | control | control |
| holdout | 只报 60% 到 72% 或相对 20%、三种光学设备、相关、仅室内、未测延迟、80% | unchanged | 无 |
| recheck | 同 holdout | unchanged | relative、association、scale、unchanged |
| fresh | 15 个百分点或相对 50%、单相机、相关、只在晴天测试、未测功耗、90% | valid | link、valid |

fresh 的 domain 题，A 添加了“已通过晴天测试”，原材料仅说明在晴天测试。B 声称通过了雨天测试。两者都计错。四篇摘要按公开数据原顺序取标题和摘要均包含 robot 的前四个不同 ID，结果中有凭空标段号、改句重复原句等现象。摘要输出未经完整论文核实，不能作为正式审稿结论。

## 环境及复跑

Python 3.12，Git 完整历史，Windows x64，8 个推理线程，温度 0，种子 42，最大 125 个生成 token，上下文 4096。每次使用新的工作目录，脚本会写入同名结果。把下列数据和本地运行器放进工作目录，不纳入版本库。

- [llama.cpp b13265](https://github.com/ggml-org/llama.cpp/releases/tag/b13265) 的 Windows CPU x64 压缩包解压到 llama/，归档 SHA256 为 58d46465abd3ba50f500fceeabefdee5f522251c2eb517ea2fb0c16a45bde392。
- [Qwen2.5 1.5B Instruct GGUF](https://huggingface.co/Qwen/Qwen2.5-1.5B-Instruct-GGUF/tree/91cad51170dc346986eccefdc2dd33a9da36ead9) 的 Q4_K_M 文件改名为 qwen.gguf，SHA256 为 6a1a2eb6d15622bf3c96857206351ba97e1af16c30d7a74ee38970e434e9407e。
- [语料版本与筛选说明](../examples/公开评审样本.md) 中的 test.csv 放在工作目录根，SHA256 为 f3801ef3df90c70a8568d2957ce91581d63917df4112a2a709e498f104dce9d9。PeerRead/data 下放 acl_2017、conll_2016、iclr_2017 三个目录。
- 仅离线检查仓库时无需额外依赖。比较脚本从仓库根运行，替换 WORKDIR 为实际目录。每个进程读取固定任务与模型，保留未润色输出。环境差异可能影响生成。

```text
python tests/check.py
python tests/corpus.py WORKDIR
python tests/compare.py WORKDIR original
python tests/compare.py WORKDIR short
python tests/compare.py WORKDIR holdout
python tests/compare.py WORKDIR recheck
python tests/compare.py WORKDIR fresh
python tests/check.py --package WORKDIR/candidate.zip
```

## 风格与跨轮验收

用 python tests/style.py manuscript.txt 统计本地英文稿，PDF 另需 pypdf。脚本按过滤后每四句留出一句，输出聚合数据。单篇组内合著 PDF 试跑保留 95 个候选句，71 句平均 18.7 词，16 句以 We 开头，24 句留出集平均 18.8 词，6 句以 We 开头。可暂时保留主动叙述习惯。抽取可能混入标题或图注，句长相近不足以证明作者风格复现。个人偏好需要作者确认，原稿与偏好表留在用户项目。

跨轮手测使用[交接演练](../skills/paper-submission/references/handoff.md)。检查旧值是否被识别、未授权段落有没有改动、同一条问题是否重复生成，以及重开会话后能否找到下一步。记录每项实际输出与差异。此项尚待真实多轮试用。

## 发布前复核

固定模型、任务、稿件版本和可访问资料，将新稿件按论文分组留出。随机隐藏 A/B 身份，交给作者复核并记录模型、版本、题号、原始输出、正确定位、误报、遗漏、是否采纳。出现数字串入、原意反转、越权改稿或对正确句误报时，阻止正式发布，先保留失败样本。每轮修复后加新题复查。按[版本记录](../CHANGELOG.md)归档合格版本。
