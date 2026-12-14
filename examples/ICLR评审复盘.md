# ICLR 2017 三篇投稿的初审与回查

选取 [PeerRead](https://github.com/allenai/PeerRead) 中 ICLR 2017 train 的连续编号 304–306。OpenReview 访问要求验证，本次使用公开存档。先读摘要和选定章节、记录初判，再打开评审内容，最后回查附录和实验段。这是局部回顾，解析文本可能包含后续修订。三篇均用于改规则，不能据此估计新版命中率。

## 复现方式

先只提供下表的稿件文件，读取 metadata.abstractText 与 metadata.sections。第一轮保存答案，第二轮再附对应评审文件。下文索引从 0 开始，指 reviews 数组。重复记录只引用一次。带评分的记录也可能含后续更新，以下只归纳所引记录的观点。

```text
用 $paper-submission 检查摘要和实验段。先写出最影响结论的一条问题，
附位置、依据和最小改法。保存这版意见，等我提供评审后再对照。
```

| 样本 | 稿件 | 评审 |
| --- | --- | --- |
| 304 | [解析文本](https://github.com/allenai/PeerRead/blob/master/data/iclr_2017/train/parsed_pdfs/304.pdf.json) | [公开记录](https://github.com/allenai/PeerRead/blob/master/data/iclr_2017/train/reviews/304.json) |
| 305 | [解析文本](https://github.com/allenai/PeerRead/blob/master/data/iclr_2017/train/parsed_pdfs/305.pdf.json) | [公开记录](https://github.com/allenai/PeerRead/blob/master/data/iclr_2017/train/reviews/305.json) |
| 306 | [解析文本](https://github.com/allenai/PeerRead/blob/master/data/iclr_2017/train/parsed_pdfs/306.pdf.json) | [公开记录](https://github.com/allenai/PeerRead/blob/master/data/iclr_2017/train/reviews/306.json) |

## 第一轮初判（整理稿）

| 论文 | 位置、判断与改法 |
| --- | --- |
| 304 · Making Neural Programming Architectures Generalize via Recursion | §3.3、§4.2、附录 A.6 的验证集和程序轨迹支持特定递归程序的保证。摘要把递归推到必要条件，四项任务不足以排除其他实现。建议明确验证集覆盖假设，把必要性降为猜想。 |
| 305 · End-to-end Optimized Image Compression | 摘要将视觉改善推广到所有图像和码率。§4 按 λ 分别训练，部分配置还有容量变化。请按码率报告逐图差值、最差样本和模型配置，区分 MS-SSIM 与人的偏好。 |
| 306 · Optimization as a Model for Few-Shot Learning | §5.1 重新划分 Mini-ImageNet。请在表 1 区分同划分复跑与原文引用，明确 64/16/20 类的划分，避免把跨划分差异归因于优化器。 |

## 第二轮对照

```text
用 $paper-submission 保留上一轮初判，逐条对照公开评审。指出漏检和分歧，
复查论文里已经回答的问题，给出修改后的建议和出处。
```

### 304 · 保证在哪个条件下失效？

记录 [4] 追问连续输入能否像离散路径一样验证，[3] 追问给定执行轨迹时方法还会在哪里失败。初判提到了适用范围，漏掉了具体反例。回查 §4.2 时，应要求作者说明验证集如何覆盖每个可达分支，以及连续输入能否约化为有限等价类。摘要中的必要性判断是独立意见。

**建议改句**　For the recursive programs studied here, the generalization guarantee depends on coverage of the base cases and reduction rules by the verification set.

### 305 · 哪个组件带来了提升？

记录 [1] 追问 JPEG 和 JPEG 2000 的实现与设置，[5] 要求区分自适应熵编码和网络深度的贡献。初判看到了容量变化，漏掉了编码器对照。回查 §6.3 已能找到 OpenJPEG 和码率选择说明，因此先从主表链接到附录，再列出仍缺的版本和参数。存档无法确定这些说明出现于哪轮修订。

**最小对照**　固定网络、测试图像和失真指标，仅切换熵编码的自适应设置，比较相同失真下的实际比特数。现有结果先写成系统级表现。图 15 的高码率 MSE 表现也提醒读者区分误差和感知质量。

### 306 · 数据在什么时候可见？

记录 [4] 认为元学习的数据划分难读，建议可视化，并追问两个门参数的作用。初判关注可比性，遗漏了每轮训练的数据流与门控消融。§5.1 明确说明作者自行实现了两种 Matching Networks，因此撤回对直接引用异划分结果的疑虑。

**建议改法**　给表 1 补一句基线来源说明，另画一张图，先标训练、验证、测试类别，再在每个任务中标出支持集、查询集及更新发生的位置。把门参数的作用单列为需要消融验证的问题。

## 用于下一篇的检查动作

先构造一个越过假设边界的输入，再检查基线配置和单因素对照。涉及多阶段学习时，沿一次训练和测试过程追踪数据与参数。每次提出缺失项前先查附录，并注明所查版本。
