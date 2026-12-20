# -*- coding: utf-8 -*-
"""第11轮：BMD统一、聚类Bootstrap、口径差异说明、校准命名、冻结流、六策略。"""
import docx
from docx.oxml.ns import qn

P = r"D:\ZK-GRU-FSO\stage1\matlab\期刊仿真_物理金标准\交付代码\2区基于帧级GRU预测的不确定度感知FSO-PCS连续速率自适应20261203_A4版_二区修订.docx"
d = docx.Document(P)


def st(p, t):
    rpr = p.runs[0]._element.find(qn('w:rPr')) if p.runs else None
    for r in list(p.runs):
        r._element.getparent().remove(r._element)
    run = p.add_run(t)
    if rpr is not None:
        run._element.insert(0, rpr.__deepcopy__(True))


log = []

# ① BMD/GMI 统一（正文全部改 BMD）
c = 0
for p in d.paragraphs:
    t = p.text
    t2 = (t.replace('MI 与 GMI 判据的偏差', 'MI 与 BMD 判据的偏差')
            .replace('MI 与 GMI 两行几乎重合', 'MI 与 BMD 两行几乎重合')
            .replace('GMI 在本文工作点上仅在少数点低于 MI', 'BMD 在本文工作点上仅在少数点低于 MI')
            .replace('把判据由互信息换成比特度量互信息（BMD/GMI）', '把判据由互信息换成比特级互信息之和（BMD）')
            .replace('换回带效率因子 0.92 的香农近似，二是', '换回带效率因子 0.92 的香农近似，二是'))
    if t2 != t:
        st(p, t2); c += 1
log.append(f'BMD统一[{c}段]')

# ② 聚类 Bootstrap + 口径差异说明
A2 = None
for p in d.paragraphs:
    if '配对重采样 4000 次所得的 95% 置信区间为 [+18.1%, +27.9%]' in p.text:
        A2 = p; break
if A2 is not None:
    t = A2.text
    OLD = ('按帧配对重采样 4000 次所得的 95% 置信区间为 [+18.1%, +27.9%]，不含零。')
    NEW = ('需要注意的是，同一独立相位屏实现内的帧存在时间相关性，按帧重采样会低估置信区间宽度。'
           '因此本文以 20 个独立测试实现为聚类单位进行配对重采样（4000 次，两臂始终抽取同一批实现、并保留实现内全部配对帧），'
           '在 447 个两臂均可评估的帧上得到增益点估计 +22.6%、95% 置信区间 [+14.9%, +27.9%]，不含零；'
           '作为对比，若按帧重采样则区间为 [+17.8%, +27.9%]，明显偏窄。完整 540 帧口径的增益为 +22.9%。'
           '上述三个数字的差异来自统计口径：+22.9% 基于完整 540 帧（未评估帧按零吞吐计），'
           '而置信区间只在两臂均可配对评估的 447 帧上计算，故点估计略有差别。')
    if OLD in t:
        st(A2, t.replace(OLD, NEW)); log.append('聚类Bootstrap')
    else:
        k = t.find('配对重采样 4000 次所得的 95% 置信区间')
        st(A2, t[:max(0, k-60)] + NEW + t[k+40:]); log.append('聚类Bootstrap(近似)')

# ③ 成功率差口径说明
A3 = '两种策略的译码成功率相差 0.5 个百分点。'
B3 = ('两种策略在完整 540 帧上的译码成功率分别为 52.0% 与 51.5%，相差 0.5 个百分点。'
      '需要说明，后文配对检验所用的 447 帧为两臂均可评估的子集（其余帧中至少一臂无可用速率、其吞吐按零计），'
      '该子集上的成功率差值为 −0.2 个百分点，与全集的 +0.5 个百分点方向不同但量级相当，'
      '两者分别对应“全集口径”与“可配对子集口径”，不宜直接互相比对。')
for p in d.paragraphs:
    if A3 in p.text:
        st(p, p.text.replace(A3, B3)); log.append('成功率口径说明'); break

# ④ Mondrian 共形 → 分档残差分位数校准 + 覆盖率公式表述
for p in d.paragraphs:
    t = p.text
    t2 = t.replace('故按湍流档分别标定（Mondrian 共形）', '故按湍流档分别做残差分位数标定（借鉴 Mondrian 分组校准思想）')
    t2 = t2.replace('则对测试帧有 P(t ≥ μ − m) ≥ 1 − α。', '即以验证集残差的经验分位数确定各档裕量，并在独立测试实现上评估其实际覆盖率。')
    if t2 != t:
        st(p, t2); log.append('校准命名与公式表述'); break

# ⑤ 冻结流“只取决于”
A5 = '在 Taylor 冻结流假设下，信道的时间统计特性只取决于无量纲比值 Tframe/τc = v·Tframe/r₀。'
B5 = ('在 Taylor 冻结流假设下，帧间时间相关性与湍流结构的横向平移距离相对于相干长度的比例密切相关。'
      '在保持空间相位屏统计特性及其他传播参数一致的条件下，具有相同 v·Tframe/r₀ 的参数组合可呈现相近的归一化时间相关特征，'
      '但这并不意味着其完整信道统计特性严格等价。')
for p in d.paragraphs:
    if A5 in p.text:
        st(p, p.text.replace(A5, B5)); log.append('冻结流软化'); break

# ⑥ §V “改善帧级预测下界”
for p in d.paragraphs:
    t = p.text
    if '帧级预测下界' in t:
        st(p, t.replace('用于调整不同信道条件下的安全 SNR 裕量，并改善速率决策的可靠性折中',
                        '用于调整不同信道条件下的安全 SNR 裕量，进一步评估其对帧级速率选择可靠性及退避策略性能的改善作用')
                  .replace('并验证其对帧级预测下界与退避策略的改善作用', '进一步评估其对帧级速率选择可靠性及退避策略性能的改善作用'))
        log.append('§V 措辞'); break

# ⑦ 六策略完整译码统计 + PAS 代理限制
A7 = '此外，虽然同一批次上六种策略均完成了完整译码，表 6 仅列出与本文结论直接相关的连续 PCS 与限幅离散 MCS 两臂；'
B7 = ('此外，同一批次上六种策略均完成了完整译码，其结果（译码吞吐 / 成功率）为：固定速率 1.813 / 43.5%、'
      'Persistence 2.179 / 50.6%、GRU 点预测 2.163 / 47.9%、GRU+退避 2.371 / 54.1%、Genie 1.694 / 32.8%、'
      '不限幅离散 MCS 1.106 / 36.2%（各臂退避系数按其自身最优设定）；表 6 仅列出与本文结论直接相关、且施加相同速率上限的'
      '连续 PCS 与限幅离散 MCS 两臂；')
for p in d.paragraphs:
    if A7 in p.text:
        st(p, p.text.replace(A7, B7)); log.append('六策略统计'); break

d.save(P)
print('✓', log)
