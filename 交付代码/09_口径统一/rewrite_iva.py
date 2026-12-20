# -*- coding: utf-8 -*-
"""§IV-A 精简重写：修正自相关/参数量表述，合并冗余，压到 4 段。"""
import docx
from docx.oxml.ns import qn

P = r"D:\ZK-GRU-FSO\stage1\matlab\期刊仿真_物理金标准\交付代码\基于帧级GRU预测的不确定度感知FSO-PCS连续速率自适应_定稿_20261124.docx"
d = docx.Document(P)


def st(p, t):
    rpr = p.runs[0]._element.find(qn('w:rPr')) if p.runs else None
    for r in list(p.runs):
        r._element.getparent().remove(r._element)
    run = p.add_run(t)
    if rpr is not None:
        run._element.insert(0, rpr.__deepcopy__(True))


P1 = ('本节回答一个问题：相对于“沿用上一帧”与线性外推，帧级预测是否有实质增益。表 2 与图 4(a) 比较五类预测器：'
      '一阶卡尔曼（KF(1st)）、一阶自回归（线性 AR）、AR 驱动的卡尔曼（AR-KF）与沿用前一帧（Persistence）。'
      '本数据上 KF(1st) 与 Persistence 完全重合，AR-KF 与线性 AR 几乎重合（图 4(b)），四者可归为两类阶梯式外推。'
      'GRU 的 RMSE 为 2.214 dB、MAE 为 1.368 dB，较线性 AR 低 0.33 dB、较 Persistence 低 0.60 dB；'
      '四种传统基线落在 2.545–2.816 dB。可见在本信道的高动态下，10 帧窗内的帧级衰落无法由线性外推或一阶滤波贴合，'
      '预测增益只能来自非线性映射。')

P2 = ('分档 RMSE 呈非单调：中档 3.018 dB 高于极强档 1.478 dB。原因不在湍流强度而在可预测性——'
      '中档帧间增量的变异系数最高（1.03）、自相关时间仅 2.9 帧，10 帧窗内可用的连贯信息最少；'
      '弱档相关时间虽更短（1.7 帧），但其 SNR 高、dB 域方差小，绝对误差仍低（0.415 dB）。'
      '需要强调，预测误差不等于决策损失：20 dB 下报废损失最大的是中档（0.65 bit/复符号），弱档几乎为零。'
      '决策损失取决于帧是否落在可达曲线上沿，而非预测误差本身。')

P3 = ('极强档 RMSE 反低于中档，源于本文的时间尺度设定：为使各档满足 Tframe/τc ≤ 1，该档等效风速被压至 0.059 m/s，'
      '帧域一阶自相关升至 0.88、以帧计的相干时间达 4.1 帧（表 1 与图 11(b)(c)），衰落轨迹更平滑；'
      '叠加 Dap/r0 = 10 时散斑统计已充分发展、dB 域摆幅收窄（相邻帧 |ΔSNR| 由强档的 2.85 dB 降至 2.12 dB）。'
      '若改用固定风速（第 IV-C 节、图 11），ρ₁ 随湍流增强而下降，RMSE 即转为单调上升。')

P4 = ('预测器是可替换部件，本节只确认结构如何定、换掉它结论是否改变。18 组 (L, H) 消融（图 4(b)）显示'
      'L3-H16 精度最优（2.215 dB，4049 参数），L2-H8 为 2.247 dB、657 参数：仅差 0.032 dB 而参数差 6.2 倍，'
      '故按参数—精度膝点取 L2-H8；继续加宽或加深只增大泛化间隙。训练中验证 RMSE 由约 2.5 dB 降至 2.13 dB，'
      '训练—验证间隙在第 20 轮后稳定于 0.37 dB 且不随轮数扩大，说明 657 参数在 3456 个训练样本上未过拟合。')

P5 = ('同族对比（图 4(c)）显示 GRU 测试 RMSE 最低（2.214 dB）；LSTM 为 2.312 dB 而参数量多约 33%，'
      '1D-CNN 与 MLP 参数更少（81、193），RMSE 却高 0.44/0.21 dB。为排除“参数多所以更准”，将四种结构'
      '均调至约 650 参数重训 5 个种子：GRU 为 2.27 dB，仍优于 LSTM（2.35）、MLP（2.44）与 1D-CNN（2.63），'
      '说明优势来自结构本身。该差距不影响本文结论——退避裕量为 m₀ + kσ，0.4 dB 的 RMSE 差异只改变 σ 中位数约 '
      '0.1 dB，远小于 0.91 dB 的裕量；故精度优先取 GRU，算力受限时可退回 1D-CNN。')

pairs = [('本节回答相对', P1), ('分档看（表 2）', P2),
         ('需说明极强档 RMSE 反而低于中档的原因', P3),
         ('预测器是实现决策规则的可替换部件', P4),
         ('同族对比（图 4(c)）表明', P5)]
before = sum(len(p.text) for p in d.paragraphs)
n = 0
for key, new in pairs:
    for p in d.paragraphs:
        if p.text.strip().startswith(key):
            st(p, new)
            n += 1
            break
    else:
        print('  ✗ 未匹配:', key)
after = sum(len(p.text) for p in d.paragraphs)
try:
    d.save(P)
except PermissionError:
    P2=P.replace('.docx','_v3.docx')
    d.save(P2)
    print('文件被占用，已保存到', P2)
print(f'改写 {n}/5 段；字数 {before} -> {after}（−{before-after}）')
