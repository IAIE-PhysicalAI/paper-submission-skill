# ICLR 2017 扩展复盘 · 8 篇改规则，5 篇留出检查

沿用 [前一轮的 PeerRead 存档](ICLR评审复盘.md)。检查 train 编号 307–322，取成功取得稿件与评论的 13 对，跳过 311、313、316。编号是存档文件名。点击稿件读 metadata.abstractText，点击评审查 reviews 数组中对应的零起始下标。每篇只选一条带评分的非元评审记录中的具体观点，保留修订说明。初读聚焦摘要片段，回查时使用可定位的解析章节。表中建议包含可补做的检查，不能据此断言原文缺少某项实验。

## 第一组 · 从初判找漏项

| 稿件 | 看评审前的追问 | 公开反馈摘意 | 对照后如何处理 |
| --- | --- | --- | --- |
| [307 目标导向对话](https://github.com/allenai/PeerRead/blob/master/data/iclr_2017/train/parsed_pdfs/307.pdf.json) | 同一对话划分下手工基线是否获得同等特征？ | [记录 3](https://github.com/allenai/PeerRead/blob/master/data/iclr_2017/train/reviews/307.json) 用户词汇与知识库不完全匹配时怎么办？ | 按精确匹配、同义改写和未见词分组，分别报告表现。 |
| [308 GAN 训练稳定性](https://github.com/allenai/PeerRead/blob/master/data/iclr_2017/train/parsed_pdfs/308.pdf.json) | 饱和证明的分布假设何时失效？ | [记录 9](https://github.com/allenai/PeerRead/blob/master/data/iclr_2017/train/reviews/308.json) 扰动方案是否有对应实验？ | 在相同训练设置下画出有无扰动时的梯度曲线，区分理论预测与实测。 |
| [309 无监督辅助任务](https://github.com/allenai/PeerRead/blob/master/data/iclr_2017/train/parsed_pdfs/309.pdf.json) | 固定更新次数后，辅助任务与经验回放各贡献多少？ | [记录 4](https://github.com/allenai/PeerRead/blob/master/data/iclr_2017/train/reviews/309.json) 训练 UNREAL 需要多少算力？ | 同时列出环境帧数、回放次数、设备与耗时。 |
| [310 多智能体交流](https://github.com/allenai/PeerRead/blob/master/data/iclr_2017/train/parsed_pdfs/310.pdf.json) | 新组合上的交流成功能否排除记住配对？ | [记录 3](https://github.com/allenai/PeerRead/blob/master/data/iclr_2017/train/reviews/310.json) 不同类别的两张图可能仅靠类别标签就能选对。 | 加入同类不同实例的干扰项，比较简单类别策略。 |
| [312 神经架构搜索](https://github.com/allenai/PeerRead/blob/master/data/iclr_2017/train/parsed_pdfs/312.pdf.json) | 同等搜索预算的随机搜索能否复现增益？ | [记录 10](https://github.com/allenai/PeerRead/blob/master/data/iclr_2017/train/reviews/312.json) 训练时间与最终质量如何关联？ | 按累计搜索时间画出当前最佳验证结果，另列最终重训成本。 |
| [314 预测未来与决策](https://github.com/allenai/PeerRead/blob/master/data/iclr_2017/train/parsed_pdfs/314.pdf.json) | 分别留出新环境和新目标，区分两类泛化。 | [记录 3](https://github.com/allenai/PeerRead/blob/master/data/iclr_2017/train/reviews/314.json) 方法获得了哪些预测目标值得关注的额外提示。 | 分别列出双方能看到的信息，再比较提供相同提示时的结果。 |
| [315 大批量训练](https://github.com/allenai/PeerRead/blob/master/data/iclr_2017/train/parsed_pdfs/315.pdf.json) | 固定优化步数再比较大小批量，检验噪声解释。 | [记录 4](https://github.com/allenai/PeerRead/blob/master/data/iclr_2017/train/reviews/315.json) 评审明确说作者已撤下尖锐度指标尺度不变的主张。 | 标记该意见已处理。关于优化步数的初判另行核查。 |
| [317 图像超分辨率](https://github.com/allenai/PeerRead/blob/master/data/iclr_2017/train/parsed_pdfs/317.pdf.json) | 区分视觉偏好、像素保真和推断目标。 | [记录 3](https://github.com/allenai/PeerRead/blob/master/data/iclr_2017/train/reviews/317.json) 评审追问是否尝试过噪声向量。 | 固定输入，比较多次采样的输出差异与重建质量。 |

## 第二组 · 保留初判再看评审

在读取以下评审前先固定资源开销、额外信息、任务捷径、理论验证和修订核对五项追问，并记录下列初判。两组来自同一会议和同一存档分区，在同一会话内分步阅读。

| 稿件 | 看评审前的追问 | 公开反馈摘意 | 对照后如何处理 |
| --- | --- | --- | --- |
| [318 图状态转换](https://github.com/allenai/PeerRead/blob/master/data/iclr_2017/train/parsed_pdfs/318.pdf.json) | 图状态转换是否借助人工规则或中间图监督？去掉这些信息能否迁移到更长序列？ | [记录 3](https://github.com/allenai/PeerRead/blob/master/data/iclr_2017/train/reviews/318.json) 漏检。评审质疑 Rule 30 的求解程度。 | §5.2.3 训练序列为 7 步。区分单步预测、整段正确和长序列外推，分别报告。 |
| [319 注意力迁移](https://github.com/allenai/PeerRead/blob/master/data/iclr_2017/train/parsed_pdfs/319.pdf.json) | 教师训练开销和学生推断开销分别是多少？等预算下普通蒸馏是否也能达到同样效果？ | [记录 2](https://github.com/allenai/PeerRead/blob/master/data/iclr_2017/train/reviews/319.json) 部分覆盖。注意到蒸馏基线，遗漏 ImageNet 实验是否充分。 | 回查 §4.2.2，单列同一学生模型下的蒸馏与注意力迁移差值。 |
| [320 视觉伺服](https://github.com/allenai/PeerRead/blob/master/data/iclr_2017/train/parsed_pdfs/320.pdf.json) | 两个数量级指环境交互还是训练耗时？基线能否使用相同的手工关键点？ | [记录 1](https://github.com/allenai/PeerRead/blob/master/data/iclr_2017/train/reviews/320.json) 漏检。评审追问改动 VGG 是否有效和小规模仿真能支持多强的结论。 | §4.1 和图 2 描述改动。固定控制器，对比原版和修改版 VGG，注明仿真范围。 |
| [321 分层强化学习](https://github.com/allenai/PeerRead/blob/master/data/iclr_2017/train/parsed_pdfs/321.pdf.json) | 计入技能预训练的交互后是否仍有优势？固定预训练预算，去掉信息正则项检查技能多样性。 | [记录 3](https://github.com/allenai/PeerRead/blob/master/data/iclr_2017/train/reviews/321.json) 部分覆盖。关注正则项，遗漏复杂迷宫中收益有限的现象和切换时机。 | 回查 §7.3 和 §8，按迷宫分列收益和失败类型，再讨论切换间隔。 |
| [322 非参数神经网络](https://github.com/allenai/PeerRead/blob/master/data/iclr_2017/train/parsed_pdfs/322.pdf.json) | 单次训练包含多少扩容尝试？计入扩容和剪枝成本后，相同时间下是否优于固定宽度搜索？ | [记录 4](https://github.com/allenai/PeerRead/blob/master/data/iclr_2017/train/reviews/322.json) 部分覆盖。都追问额外耗时，初判漏掉坐标变换开销与 convex 数据集上的退化。 | 结合 §4.1 与 §7.4.1 分列每步开销、总耗时、网络宽度和验证误差。 |

只有同一具体比较或组件被提到才记为部分覆盖。319、321、322 部分覆盖，318、320 漏检。单条意见无法代表整篇评审，初判也可能提出其他合理问题。本轮没有同稿旧版对照，不能估计相对提升。

## 下一轮待验

由 318、320 的漏检补入一项检查。先选最能挑战摘要的一项任务，核对最弱结果，再查被改动的模块与原版的直接比较。这项补充需用新样本复测。

试用时把下列提问与任一稿件单独交给 Skill，保存输出后再打开右侧评审。若解析文本缺图，记录待核实项。

```text
用 $paper-submission 根据摘要提出一个最可能改变结论的追问。
回查正文和附录，列出已有回答、仍缺的证据及最小改法。先不要读评审。
```
