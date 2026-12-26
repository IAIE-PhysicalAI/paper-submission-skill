# 四次公开评审回查 · 哪些意见值得写进论文

本轮从 PeerRead 的 ICLR 2017 train 存档按编号 323–332 尝试取稿，成功读到下面四篇的解析文本。其余六个路径未取到，不推断原因。先按 V0.4 的阅读方式查看摘要与选定章节，保存下表，再打开评审记录，最后按意见回查章节。每篇选一条有评分的意见，排除重复文本。这里只展示概述和建议，没有改动原稿。初判与回查由同一 AI 完成，未进行人类盲评。

## 打开评审前的记录

| 投稿与原文 | 阅读位置 | 初判 |
| --- | --- | --- |
| [324](https://github.com/allenai/PeerRead/blob/master/data/iclr_2017/train/parsed_pdfs/324.pdf.json) | 摘要和附录 §6.2 | 已有耗时实测，勿要求从零补测。34% 和 38% 是特定模型的最大计算节省，延迟比较受 GPU 和批大小 128 约束。区分 FLOP、批量耗时与单次请求延迟。 |
| [329](https://github.com/allenai/PeerRead/blob/master/data/iclr_2017/train/parsed_pdfs/329.pdf.json) | §5.1 和讨论 | 分监督条件报告 Inception 分数，网络规模也不同。要归因于新损失，核对同架构、同标签预算下的对照。 |
| [331](https://github.com/allenai/PeerRead/blob/master/data/iclr_2017/train/parsed_pdfs/331.pdf.json) | 摘要、§5.1、§6 | 迁移依赖共享代理技能。计入学习代理技能的成本后加速是否仍成立？只在模拟机械臂上验证，换代理技能与真实机器人均需另查。 |
| [332](https://github.com/allenai/PeerRead/blob/master/data/iclr_2017/train/parsed_pdfs/332.pdf.json) | 摘要和 §3.1 | 41 张图像上的秩相关从 0.460 到 0.659，单凭两个系数无法认定差异显著。检查相关样本的不确定性，保留人类知觉机制为猜想。 |

## 查完评审后，哪些建议要改

| 评审（数组下标从零开始） | 对照与判定 | 建议写回稿件的动作 |
| --- | --- | --- |
| [324，记录 5](https://github.com/allenai/PeerRead/blob/master/data/iclr_2017/train/reviews/324.json) | **版本分歧**。评论质疑实际加速、随机剪枝和激活量基线缺失。存档 §4.4、§4.5、附录 §6.2 已涉及这三项。 | 暂不要求重复做实验。摘要区分计算量与硬件耗时，主文补指向表 3 的引用。没有原始时间线，不能断定评审漏读。 |
| [329，记录 5](https://github.com/allenai/PeerRead/blob/master/data/iclr_2017/train/reviews/329.json) | **部分覆盖**。初判问损失是否有独立贡献，评审还关心不同设计的相对作用和非线性特征空间下的理论解释。 | 先查 §3.1 对 Φ 的讨论。把依赖假设的解释与观察分开，列出仍需要的同预算变体，勿宣称作者没有讨论。 |
| [331，记录 7](https://github.com/allenai/PeerRead/blob/master/data/iclr_2017/train/reviews/331.json) | **漏检**。初判偏重代理技能的成本，评审追问时间对齐有误时能否迁移。§3.3.2 已描述动态时间规整。 | 区分“已有缓解方法”和“已测误配鲁棒性”。找不同步速下的结果，缺证据时建议扰动对应关系，再看目标任务表现。 |
| [332，记录 4](https://github.com/allenai/PeerRead/blob/master/data/iclr_2017/train/reviews/332.json) | **部分覆盖**。双方都关心人类知觉外推。评审还追问把相似度矩阵压成树是否损失信息。 | §3.1 明确比较的是树间的秩相关。如果原始成对判断可用，建议并列报告。只有层次合并记录时说明差别，不虚构原始矩阵。 |

这四篇用于发现错误，不能用来估算命中率。下一篇复核前，先查旧问题是否仍然成立，再检查评价指标有没有丢掉关键差异。对应改动见[证据复核](../skills/paper-submission/references/evidence-audit.md)和[公开评审](../skills/paper-submission/references/openreview.md)。
