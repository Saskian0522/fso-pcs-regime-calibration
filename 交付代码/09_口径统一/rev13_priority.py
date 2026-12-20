# -*- coding: utf-8 -*-
"""第13轮：固定速率统一、BMD改名、MCS调参定位、CI口径统一、近近似重复。"""
import docx
import re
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


def cell(c, t):
    for r in list(c.paragraphs[0].runs):
        r._element.getparent().remove(r._element)
    c.paragraphs[0].add_run(t)


log = []

# ① 固定速率基线统一（p19 处 H=8 → H=5.5）
A1 = ('需要说明，表中的固定均匀 256-QAM 参考基线取 H = 8，而当前 PAS 结构下 256-QAM 的成形熵上限为 6.67 bit/复符号，'
      '两者并不处于严格同一的 PAS 动作空间；因此表 3 中相对固定速率的增益用于衡量帧级自适应相对于固定调制配置的代理性能变化，'
      '不应理解为完整 PAS 系统的实际吞吐增益。')
B1 = ('需要说明，表中的固定速率基线取 256-QAM、H = 5.5（净速率 4.167 bit/复符号），该配置由熵表在标称工作点处选定；'
      '若强制采用均匀 256-QAM（H = 8，净速率 6.667），则在本测试集 SNR 范围内互信息始终达不到该速率、交付率为零，'
      '故不构成有意义的固定基线。表 3 中相对固定速率的增益用于衡量帧级自适应相对于固定调制配置的代理性能变化，'
      '应理解为完整 PAS 约束下的系统级参考，而非与某个均匀 QAM 参考点的逐比特对比。')
for p in d.paragraphs:
    if A1 in p.text:
        st(p, p.text.replace(A1, B1)); log.append('p19固定速率统一'); break

# ② 图2 说明：明确是示意配置
A2 = '上排为正常帧（t = 24.01 dB）：固定配置取 H = 8 的均匀分布；'
B2 = ('上排为正常帧（t = 24.01 dB）：作为对照示意，此处固定配置取 H = 8 的均匀分布（注意该均匀配置仅为星座形态示意，'
      '表 3 所用的实际固定速率基线为 H = 5.5，见第 II-A 节）；')
for p in d.paragraphs:
    if A2 in p.text:
        st(p, p.text.replace(A2, B2)); log.append('图2说明'); break

# ③ 表4 BMD → 截断比特级互信息
for tb in d.tables:
    if tb.rows[0].cells[0].text.strip() == '判据':
        for row in tb.rows:
            if row.cells[0].text.strip() == 'BMD':
                cell(row.cells[0], 'R_b（截断）'); log.append('表4改名'); break
        break

# ④ R_used 定义措辞
A4 = '故所用对照值满足R_used = min(R_b, I(X;Y))。两者对应不同的译码度量；'
B4 = ('故实现中所用对照值满足 R_used = min(R_b, I(X;Y))。需要强调，R_used 是“截断后的比特级互信息之和”，'
      '并非严格意义的 BMD 可达率；本文仅将它作为对照指标，用于检验结论对判据选择的敏感性，而不声称它与 R_BMD 等价。')
for p in d.paragraphs:
    if A4 in p.text:
        st(p, p.text.replace(A4, B4)); log.append('R_used措辞'); break

# ⑤ MCS k 定位为探索性
A5 = '后者依赖测试集译码结果，属事后对齐，相关偏差已在第 IV-D 节说明。'
B5 = ('后者依赖测试集译码结果，属事后对齐。因此第 IV-D 节的 +22.9% 应定位为“事后匹配可靠性工作点下的探索性比较”，'
      '而非独立测试条件下的无偏性能增益；作为补充，两臂取同一 k = 2.5 时（PCS 52.0%/2.220，MCS 58.7%/1.958）给出的是'
      '同一退避系数下的性能权衡，不构成等可靠性对照。')
for p in d.paragraphs:
    if A5 in p.text:
        st(p, p.text.replace(A5, B5)); log.append('MCS探索性定位'); break

# ⑥ 摘要 CI 口径统一（改为 447 帧 +22.6% 与对应 CI，并注明 540 帧为 +22.9%）
for p in d.paragraphs:
    if p.text.strip().startswith('摘　要'):
        t = p.text
        t2 = t.replace('连续 PCS 的译码吞吐较施加相同速率上限的离散 MCS 提高 22.9%，配对重采样得到的 95% 置信区间为 [+14.9%, +27.9%]',
                       '在可配对评估的帧上，连续 PCS 的译码吞吐较施加相同速率上限的离散 MCS 提高 22.6%'
                       '（完整 540 帧口径为 22.9%），以独立测试实现为聚类单位的配对重采样给出 95% 置信区间 [+14.9%, +27.9%]')
        if t2 != t:
            st(p, t2); log.append('摘要CI口径'); break

# ⑦ 英文摘要同步
for p in d.paragraphs:
    if p.text.strip().startswith('Abstract') and '22.9' in p.text:
        t = p.text
        t2 = (t.replace('continuous PCS improves the decoded goodput by 22.9% over discrete MCS subject to the same maximum-rate constraint, with a 95% confidence interval of [+14.9%, +27.9%] obtained by paired resampling',
                        'continuous PCS improves the decoded goodput by 22.6% over discrete MCS subject to the same maximum-rate constraint '
                        '(22.9% over the full set of 540 frames), with a 95% confidence interval of [+14.9%, +27.9%] obtained by paired '
                        'resampling clustered on independent channel realizations'))
        if t2 != t:
            st(p, t2); log.append('英文摘要CI'); break

# ⑧ 重复词与措辞统一
c = 0
for p in d.paragraphs:
    t = p.text
    t2 = (t.replace('近似近似等可靠性', '近似等可靠性')
            .replace('译码成功率基本一致', '译码成功率未观察到显著差异')
            .replace('等于统计等效', '等于统计等效性证明'))
    if t2 != t:
        st(p, t2); c += 1
log.append(f'措辞修正[{c}段]')

d.save(P)
print('✓', log)
