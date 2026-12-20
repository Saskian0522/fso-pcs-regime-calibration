# -*- coding: utf-8 -*-
"""第15轮（终）：分档失败率统一、固定基线称呼、22.6/22.9/CI、英文摘要、细节。"""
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

# ① 固定基线称呼（均匀 QAM → 固定成形配置）
for p in d.paragraphs:
    if '固定速率策略作为传统均匀 QAM 参考基线' in p.text:
        st(p, p.text.replace(
            '固定速率策略作为传统均匀 QAM 参考基线，用于表征固定调制配置下的性能；',
            '该固定速率策略采用固定的 256-QAM 成形配置（H = 5.5 bit/复符号），用于表征不进行帧级速率自适应时的系统性能；'
            '需要指出，该配置并非均匀 256-QAM，而是在所有帧上保持相同成形熵的固定 PCS 配置；'))
        log.append('固定基线称呼'); break

# ② 图6 四档失败率与表7 统一
for p in d.paragraphs:
    if '四档报废率分别为 1.5%、7.8%、17.4% 与 37.8%' in p.text:
        st(p, p.text.replace(
            '四档报废率分别为 1.5%、7.8%、17.4% 与 37.8%，加权为 16.1%（由未取整数据计算，表 7 中的 16.0% 系取整后数值）',
            '四档整帧失败率分别为 0.0%、7.8%、18.1% 与 37.4%，加权为 15.8%，与表 7 一致（图 6 展示的是按分档残差校准'
            '（q = 0.90）后的策略，而非表 3 的经验退避策略）'))
        log.append('图6失败率统一'); break
for p in d.paragraphs:
    if p.text.strip().startswith('图 6　'):
        st(p, ('图 6　帧级决策图（分档残差校准，目标覆盖率 q = 0.9，即误覆盖率 α = 0.1）：每点为一条帧'
               '（横轴真实 SNR t，纵轴选定净速率 R*），黑线为可达上界 Rach(t)，浅红区为不可达区；绿点为交付帧，'
               '红叉为报废帧。四档整帧失败率分别为 0.0%、7.8%、18.1% 与 37.4%，加权 15.8%'))
        log.append('图6题注'); break

# ③ 结论中 22.9% + CI 统一为 22.6%
for p in d.paragraphs:
    t = p.text
    if '连续 PCS 的译码吞吐较限幅离散 MCS 高 22.9%（95% CI 14.9%–27.9%，以独立实现为聚类单位）' in t:
        st(p, t.replace('连续 PCS 的译码吞吐较限幅离散 MCS 高 22.9%（95% CI 14.9%–27.9%，以独立实现为聚类单位）',
                        '连续 PCS 的译码吞吐较限幅离散 MCS 高 22.6%（95% CI 14.9%–27.9%，以独立实现为聚类单位；'
                        '完整 540 帧口径为 22.9%）'))
        log.append('结论CI统一'); break

# ④ 中英文摘要的可靠性表述
for p in d.paragraphs:
    if p.text.strip().startswith('Abstract'):
        t = p.text
        t2 = t.replace('under nearly identical decoding success rates',
                       'with no statistically significant difference in decoding success rate observed in the main test-set comparison')
        if t2 != t:
            st(p, t2); log.append('英文摘要'); break
c = 0
for p in d.paragraphs:
    t = p.text
    t2 = t.replace('在译码成功率未观察到显著差异的条件下', '在主测试集上未观察到译码成功率显著差异的条件下')
    if t2 != t:
        st(p, t2); c += 1
if c:
    log.append(f'中文摘要[{c}段]')

# ⑤ 细节：裕量 3.68→3.67、BMD判据→截断比特互信息判据、上界表述
REP = [
    ('弱、中、强、极强四档的裕量分别为 0.39、3.68、3.04 与 1.47 dB', '弱、中、强、极强四档的裕量分别为 0.39、3.67、3.04 与 1.47 dB'),
    ('MI 与 BMD 判据的偏差分别为', 'MI 与截断比特互信息判据的偏差分别为'),
    ('代理判据在四档分别偏乐观', '代理判据在四档分别偏乐观'),
    ('故上述代理结果应作上界理解', '故代理口径结果反映理想化可达率判据下的性能，通常较真实有限长度译码结果乐观，不应直接解释为实际系统吞吐'),
    ('故代理结果应作上界理解', '故代理口径结果反映理想化可达率判据下的性能，通常较真实有限长度译码结果乐观，不应直接解释为实际系统吞吐'),
    ('代理判据在四档分别偏乐观 40/18/28/27 个百分点，故代理结果应作上界理解',
     '代理判据在四档分别偏乐观 40/18/28/27 个百分点，故代理口径结果反映理想化可达率判据下的性能，通常较真实有限长度译码结果乐观'),
]
c2 = 0
for p in d.paragraphs:
    t = p.text; t2 = t
    for a, b in REP:
        t2 = t2.replace(a, b)
    if t2 != t:
        st(p, t2); c2 += 1
log.append(f'细节[{c2}段]')

# ⑥ 留出验证分组方式说明
for p in d.paragraphs:
    if '按独立实现编号奇偶将 20 个实现分为校准半集' in p.text:
        st(p, p.text.replace(
            '按独立实现编号奇偶将 20 个实现分为校准半集（10 个）与测试半集（10 个）',
            '在每个湍流档内部按独立实现编号奇偶分别划分，使四档在校准半集与留出半集中各占 5 个实现（共 10 + 10 个）'))
        log.append('留出分组说明'); break

d.save(P)
print('✓', log)
