# 同一份 ACT 材料，如何从初判走到返修

实验数据取自 [ACT 论文 v1 第 8 页表 I、II](https://arxiv.org/pdf/2304.13705v1#page=8)。下方初稿与评审问题为演练编写。真实评审对照见 [ICLR 复盘](ICLR扩展复盘.md)。

## 可直接复制的输入

```text
用 $paper-submission 修改以下结果段并拟一条英文回复。只使用给定材料。

初稿：ACT 在所有实机任务上均大幅领先四个基线，动作分块因此解决了长序列操作。
材料：表 I 的两项实机任务比较了四个基线。表 II 另外四项只比较 BeT。
表 I 的 Slot Battery 最终成功率为 96%。表 II 的 Thread Velcro 中，
达到 Lift、Grasp、Insert 的比例分别为 92%、40%、20%，分母均为全部试验。
评审问题 R1：所有任务都比较了四个基线吗？能将结果归因于动作分块吗？
```

## 逐项修改

| 初稿中的判断 | 回查发现 | 修改决定 |
| --- | --- | --- |
| 所有实机任务均比较了四个基线 | 两张表的比较范围不同 | 分两句说明基线，去掉跨任务的统一排名 |
| 大幅领先 | 所给材料没有各基线的差值 | 报告任务终点，保留表现较弱的穿带任务 |
| 动作分块解决了长序列操作 | 表格提供系统级结果 | 删除单组件因果判断。如需恢复，固定其他条件改变动作块长度 |

## 建议结果段

表 I 在两项实机任务中比较了 ACT 和四个基线，表 II 在其余四项中比较了 ACT 和 BeT。ACT 在安装电池任务中的成功率为 96%。在穿魔术贴任务中，92% 的试验完成了抬起动作，40% 完成抓取，最终有 20% 成功穿入。

## 给 R1 的候选回复

> Table I compares ACT with four baselines on two real-world tasks. Table II compares ACT with BeT on the remaining four. These comparisons evaluate the full policy. Isolating the contribution of action chunking would require a controlled comparison on the same tasks.

## 验收

- 两张表的任务数合计为 6，四基线的范围只覆盖其中两项。
- 三个阶段使用同一分母，不能把 92%、40%、20% 相乘。
- 回复逐项回答 R1，未声称补做了实验。实际采用时，将建议段写入工作稿，重新打开核对位置后再说明修改落在哪一节。

可用同一输入对比不同版本。固定模型与可用材料，分别在新会话运行，逐项记录通过、遗漏和原句证据。以上是预期输出示范。
