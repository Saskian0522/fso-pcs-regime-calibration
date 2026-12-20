# -*- coding: utf-8 -*-
"""修正结果章之前的文字问题与公式编号。"""
import re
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

# ---------- ① 重复字修正 ----------
DUP = [
    ('大气湍流引起的大气湍流引起的信道衰落', '大气湍流引起的信道衰落'),
    ('Channel  Channel fades', 'Channel fades'),
    ('每档生成每档生成', '每档生成'),
    ('该判据的该判据的可信度', '该判据的可信度'),
]
c = 0
for p in d.paragraphs:
    t = p.text; t2 = t
    for a, b in DUP:
        t2 = t2.replace(a, b)
    if t2 != t:
        st(p, t2); c += 1
log.append(f'重复字[{c}段]')

# ---------- ② §II 标题从段末拆出 ----------
for p in d.paragraphs:
    if '第 II 节为系统模型与数据集' in p.text and 'II. 系统模型与数据集' in p.text:
        st(p, '第 II 节为系统模型与数据集，第 III 节为方法，第 IV 节为结果，第 V 节为讨论与结论。')
        import copy
        newp = copy.deepcopy(p._p)
        for r in newp.findall(qn('w:r')):
            newp.remove(r)
        p._p.addnext(newp)
        from docx.text.paragraph import Paragraph
        st(Paragraph(newp, p._parent), 'II. 系统模型与数据集')
        log.append('拆出§II标题')
        break

# ---------- ③ 删除式 (7) 并重编号 ----------
target = None
for p in d.paragraphs:
    if p.text.strip() == '(7)':
        target = p; break
if target is not None:
    target._p.getparent().remove(target._p)
    log.append('删除式(7)')

MAP = {n: n-1 for n in range(8, 18)}
c2 = 0
for p in d.paragraphs:
    t = p.text.strip()
    m = re.fullmatch(r'\((\d+)\)', t)
    if m and int(m.group(1)) in MAP:
        st(p, '(%d)' % MAP[int(m.group(1))]); c2 += 1
log.append(f'公式号前移[{c2}个]')

# ---------- ④ 正文公式引用修正 ----------
REF = [
    ('见式（10）、式（11）', '见式（9）、式（10）'),
    ('见式（12）、式（13）', '见式（11）、式（12）'),
    ('（式 (14)–(16)）', '（式 (13)–(15)）'),
    ('式 (15) 是真实 FEC 译码的代理判据', '式 (14) 是真实 FEC 译码的代理判据'),
    ('见式 (16)，单位为 bit/复符号', '见式 (15)，单位为 bit/复符号'),
    ('由式 (6) 计算输入符号', '由式 (6) 计算输入符号'),
]
c3 = 0
for p in d.paragraphs:
    t = p.text; t2 = t
    for a, b in REF:
        t2 = t2.replace(a, b)
    if t2 != t:
        st(p, t2); c3 += 1
log.append(f'引用修正[{c3}段]')

# ---------- ⑤ 术语与符号 ----------
FIX = [
    ('速率模型采用成型净速率', '速率模型采用成形净速率'),
    ('耦合效率 ηc[22]', '耦合效率 ηc[22]'),
    ('所以联合互信息为判据', '故本文采用联合互信息作为判据'),
    ('等价地写作，其中为各配置净速率的上包络为',
     '等价地写作下述包络形式，其中为各配置净速率的上包络：'),
    ('第 IV-A 节 (L, H) 消融中的 L 与 H 分别表示 GRU 层数与每层隐藏单元数，与成形熵 H 无关',
     '第 IV-A 节结构消融中的 L 与 N 分别表示 GRU 层数与每层隐藏单元数，与成形熵 H 无关'),
]
c4 = 0
for p in d.paragraphs:
    t = p.text; t2 = t
    for a, b in FIX:
        t2 = t2.replace(a, b)
    if t2 != t:
        st(p, t2); c4 += 1
log.append(f'术语[{c4}段]')

d.save(P)
print('✓', log)

# 复核
d2 = docx.Document(P)
nums = [p.text.strip() for p in d2.paragraphs if re.fullmatch(r'\(\d+\)', p.text.strip())]
print('公式号序列:', nums)
t = '\n'.join(p.text for p in d2.paragraphs)
for k in ['大气湍流引起的大气湍流', 'Channel  Channel', '每档生成每档生成', '该判据的该判据']:
    if k in t:
        print('⚠ 残留:', k)
