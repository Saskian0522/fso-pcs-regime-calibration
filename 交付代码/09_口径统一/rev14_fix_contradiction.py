# -*- coding: utf-8 -*-
"""第14轮：修正受约束后遗留的三处矛盾。"""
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

# ① “未施加约束”段落改为“已施加”
OLD1 = ('第 IV-D 节的真实译码对照在此约束下进行。第 IV-B、IV-C 节的代理口径结果未施加该约束，其中成形 256-QAM 的 H 最高取到 8，'
        '净速率高于 5.33 的动作在现有 PAS 结构下并不可实现（均匀 256-QAM 的固定速率策略除外）。这部分数值应按上界理解；'
        '施加约束后的定量影响需重跑主闭环才能确定，本文将其列为后续工作。')
NEW1 = ('第 IV-B、IV-C 节的代理口径结果与该约束一致：代理闭环的动作空间已按上式筛选，28 个候选配置中保留 20 个，'
        '被剔除的是 4-QAM H = 2.0、16-QAM H = 3.5/4.0、64-QAM H = 5.5/6.0 与 256-QAM H = 7.0/7.5/8.0 等超出熵上限的配置。'
        '第 IV-D 节的真实译码对照同样在此约束下进行。需要指出，表 3 中的离散 MCS 基线采用均匀映射、通过改变码率而非成形熵调节速率，'
        '其动作空间不受上式约束，因此代理口径下 PCS 相对 MCS 的比较并未对 MCS 施加同等的速率上限；'
        '施加相同速率上限的公平对照在第 IV-D 节给出。')
for p in d.paragraphs:
    if OLD1 in p.text:
        st(p, p.text.replace(OLD1, NEW1)); log.append('约束说明段'); break

# ② 11.9% → 3.9%（含上下文调整）
REP = [
    ('较离散 MCS 基线提高 11.9%', '较未施加速率上限的离散 MCS 基线提高 3.9%'),
    ('连续速率 PCS 相对其高出 11.9%（20 个独立实现全部为正，p < 0.001），且增益随湍流增强由 10.3% 增至 25.0%',
     '连续速率 PCS 相对其高出 3.9%（该值为未对 MCS 施加速率上限的保守比较；施加相同速率上限的公平对照见第 IV-D 节）'),
    ('较同预测的离散 MCS 高 11.9%', '较未施加上限的离散 MCS 高 3.9%'),
    ('代理口径下为 11.9%（3.049 对 2.725 bit/复符号）', '代理口径下为 3.9%（2.832 对 2.725 bit/复符号，未对 MCS 施加同等速率上限）'),
    ('11.9%', '3.9%'),
]
cnt = 0
for p in d.paragraphs:
    t = p.text; t2 = t
    for a, b in REP:
        t2 = t2.replace(a, b)
    if t2 != t:
        st(p, t2); cnt += 1
log.append(f'11.9%→3.9%[{cnt}段]')

d.save(P)
print('✓', log)
t = '\n'.join(p.text for p in docx.Document(P).paragraphs)
print('残留 11.9%:', t.count('11.9%'), ' 残留 未施加该约束:', t.count('未施加该约束'), ' 残留 最高取到 8:', t.count('最高取到 8'))
print('新 3.9% 出现:', t.count('3.9%'))
