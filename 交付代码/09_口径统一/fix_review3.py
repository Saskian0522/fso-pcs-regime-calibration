# -*- coding: utf-8 -*-
"""按审稿意见修母版：C1 表 6 数据、C2 动作空间矛盾、摘要与英文、双'其三'。"""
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


# ---------- C1：表 6 换成 CSV 原值（540 帧口径）----------
t6 = None
for t in d.tables:
    if t.rows[0].cells[0].text.strip() == '策略' and '退避系数' in t.rows[0].cells[1].text:
        t6 = t
if t6 is not None:
    fix = {1: ['52.0%', '2.220'], 2: ['51.5%', '1.807']}
    for ri, vals in fix.items():
        for j, v in zip((2, 3), vals):
            for r in list(t6.rows[ri].cells[j].paragraphs[0].runs):
                r._element.getparent().remove(r._element)
            t6.rows[ri].cells[j].paragraphs[0].add_run(v)
    print('C1 表 6 已改为 CSV 原值')

# ---------- C2a：删掉 §IV-B 里不实的“同界”声明 ----------
for p in d.paragraphs:
    t = p.text
    if '并同样施加 R ≤ 5.17 bit/复符号的 PAS 可行性上限' in t:
        st(p, t.replace('并同样施加 R ≤ 5.17 bit/复符号的 PAS 可行性上限'
                        '（与连续速率臂一致，保证动作空间对称）',
                        '（其动作集合为 16 种离散 MCS；两臂的速率上限差异在第 IV-H 节单独讨论）'))
        print('C2a §IV-B 已改')
        break

# ---------- C2b：§III-A 可行域段限定作用范围 ----------
for p in d.paragraphs:
    t = p.text
    if t.strip().startswith('需要说明动作空间的可实现边界'):
        st(p, '需要说明动作空间的可实现边界。在真实 PAS 实现中，成形熵不能脱离 FEC 结构独立选择：'
              '动作须满足 H ≤ r_FEC·m（m = log₂M），对应净速率上限 R_max = (2r_FEC−1)m。'
              '当 r_FEC = 5/6 时，256/64/16-QAM 的熵上限分别为 6.67/5.00/3.33 bit/复符号，'
              '净速率上限为 5.33/4.00/2.67 bit/复符号；考虑 0.5 bit 网格，实际可选点还需下取至最近格点。'
              '该约束用于裁剪真实 PAS 实现的候选动作（第 IV-H 节即在此约束下比较）。'
              '需要说明，第 IV-B 至 IV-G 的主结果是代理判据口径，未施加该约束，'
              '因此其中弱档与固定速率的数值可高于 5.33；该差异对结论的影响在第 IV-H 节与第 V 节讨论。')
        print('C2b §III-A 已限定范围')
        break

# ---------- C2c：§V 其四补一句，与主结果口径一致 ----------
for p in d.paragraphs:
    if p.text.strip().startswith('其四，本文采用连续成形熵描述 PCS 的速率调节'):
        st(p, p.text.replace('本文的单帧 PAS 测试验证了若干代表性成形工作点',
                             '需要指出，主结果（表 3、图 5）为代理口径、未施加 H ≤ r·m 约束；'
                             '施加该约束后的等可靠性对照见表 6，总体口径的完整重跑留作后续工作。'
                             '本文的单帧 PAS 测试验证了若干代表性成形工作点'))
        print('C2c §V 已补口径说明')
        break

# ---------- 摘要修正 ----------
p1 = d.paragraphs[1]
t = p1.text
t = t.replace('代理判据在强/极强档偏乐观 40/21/34/27 个百分点',
              '代理判据在四档分别偏乐观 40/21/34/27 个百分点')
t = t.replace('该增益在完整 PAS 译码、等可靠性条件下为 +22.9%（95% CI 18.1%–27.9%）',
              '该增益在完整 PAS 译码、等可靠性条件下（540 帧，两臂 k 分别取 2.5 与 1.0）为 '
              '+22.9%（95% CI 18.1%–27.9%）')
st(p1, t)
print('摘要已修')

# ---------- 英文摘要修正 ----------
p3 = d.paragraphs[3]
t = p3.text
t = t.replace('"predict-back off-select entropy"', '"predict–back off–select entropy"')
t = t.replace('predict-back off-select entropy', 'predict–back off–select entropy')
t = t.replace('i.e. it trades safety for reliability rather than throughput',
              'i.e. it improves reliability at negligible throughput cost')
t = t.replace('Under an equal-reliability constraint',
              'The surrogate criterion is optimistic by 40/21/34/27 percentage points across the four regimes, '
              'and the back-off gain requires slow fading. Under an equal-reliability constraint')
st(p3, t)
print('英文摘要已修')

# ---------- 双“其三” ----------
seen = 0
for p in d.paragraphs:
    ts = p.text.strip()
    if ts.startswith('其三，'):
        seen += 1
        if seen == 2:
            st(p, ts.replace('其三，', '其四，', 1))
            print('双“其三”已改为其四')
            break

d.save(P)
print('saved')
