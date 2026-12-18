# Methodology Figure 方法图

## 先画推理主路径，再补训练信息

1. 从一次真实调用开始，写出输入、关键变换、输出。沿图走一遍，确认每个输入在该时刻可获得。给箭头标出传递的量，例如观测、特征、权重、动作序列。
2. 把贡献写成操作。若贡献是按可靠性调节触觉特征，就明确标出谁计算权重、权重乘在哪里、融合发生在乘法之前还是之后。普通编码器可以合并显示。
3. 将训练标签、损失和教师网络放在单独区域。图例解释实线、虚线和冻结标识。区分参数冻结、停止梯度和推理时移除，这三种状态分别核对代码。
4. 多尺度结构先画全局，再在局部框展开关键步骤。主图与放大框使用相同的输入输出名称。时序模型标清 t、历史窗口、预测步长与执行步长。
5. 给贡献找一个可检验的对照。指出去掉哪个操作、保留哪些输入、在哪张实验表验证。初稿可标“待验证”，终稿引用实际表号。

## 可照着画的草图

以下为假设采用标量门控和可靠性监督的方案。按实际实现替换模块、公式和损失。

```mermaid
flowchart LR
    V[相机图像] --> E[视觉编码器]
    T[触觉观测] --> H[触觉编码器]
    H -->|触觉特征 h| M((乘法))
    H --> G[估计可靠性]
    G -->|权重 g| M
    E -->|视觉特征| F[融合]
    M -->|g × h| F
    F --> P[策略头]
    P --> A[动作序列]
    subgraph Train[仅训练]
        Y[可靠性标签] -.-> L[监督损失]
    end
    G -.-> L
    classDef key fill:#ffecb3,stroke:#704900,color:#222
    class G,M key
```

实线表示推理数据流，虚线表示计算训练损失所需的输入。高亮估计器和乘法节点，读者能定位权重的来源和作用点。若实际没有可靠性标签，删除整条监督支路。可以把固定 g 为 1 作为一个候选对照，另行说明是在训练还是推理阶段固定。

**英文图注模板**

> Overview of [method]. The reliability estimator predicts a weight from tactile features. The policy receives the weighted features together with visual features. Dashed edges indicate inputs to the auxiliary loss used only during training.

**读图练习**　ACT 图 4 把训练时使用的编码器与策略解码器分开；图 5 另行解释动作块和时间集成。借鉴时，若一张图需要同时解释网络拓扑和跨时刻行为，可以拆成共享符号的两幅图。[Zhao 等，ACT，图 4–5](https://arxiv.org/pdf/2304.13705v1#page=4)

[交付前检查](checklist.md)
