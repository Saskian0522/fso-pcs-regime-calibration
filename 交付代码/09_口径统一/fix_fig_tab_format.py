# -*- coding: utf-8 -*-
"""#15/#17：修正下划线下标、补图注单位、统一表头单位。"""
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


def st_sub(p, t, token):
    """把 t 中的 token（形如 'r_FEC'）渲染成 基体+下标"""
    base, sub = token.split('_', 1)
    rpr = p.runs[0]._element.find(qn('w:rPr')) if p.runs else None
    for r in list(p.runs):
        r._element.getparent().remove(r._element)
    for k, seg in enumerate(t.split(token)):
        if k > 0:
            a = p.add_run(base)
            if rpr is not None:
                a._element.insert(0, rpr.__deepcopy__(True))
            b = p.add_run(sub)
            b.font.subscript = True
            if rpr is not None:
                b._element.insert(0, rpr.__deepcopy__(True))
        if seg:
            run = p.add_run(seg)
            if rpr is not None:
                run._element.insert(0, rpr.__deepcopy__(True))


# ① 下划线下标
n = 0
for p in d.paragraphs:
    t = p.text
    if 'r_FEC' in t:
        st_sub(p, t, 'r_FEC'); n += 1; print('✓ 段 r_FEC → 真下标')
    elif 'R_ach' in t:
        st_sub(p, t, 'R_ach'); n += 1; print('✓ 段 R_ach → 真下标')
    elif 'η_c' in t:
        st_sub(p, t, 'η_c'); n += 1; print('✓ 段 η_c → 真下标')
print('下标修正', n, '段')

# ② 图注补单位 / 符号统一
REPL = [
    ('图 3　BMC-MC 可达熵表：四条彩色曲线为 4/16/64/256-QAM 的可达熵',
     '图 3　BMC-MC 可达熵表（横轴 γ 为等效 SNR，单位 dB；纵轴为可达熵，单位 bit/复符号）：四条彩色曲线为 4/16/64/256-QAM 的可达熵'),
    ('图 4　预测器选型：(a) 五类预测器的总体 RMSE；',
     '图 4　预测器选型：(a) 五类预测器的总体 RMSE（单位 dB）；'),
    ('图 5　分档闭环有效吞吐：柱为按实现的平均值，误差棒为 95% 置信区间',
     '图 5　分档闭环有效吞吐（单位 bit/复符号）：柱为按实现的平均值，误差棒为按实现的 95% 置信区间'),
    ('图 6　帧级决策图（分档共形退避，α = 0.9）',
     '图 6　帧级决策图（分档共形退避，目标覆盖率 q = 0.9，即误覆盖率 α = 0.1）'),
    ('图 9　适用边界：固定风速与慢衰落设定下的 (a) 一步 RMSE、',
     '图 9　适用边界：固定风速与慢衰落设定下的 (a) 一步 RMSE（dB）、'),
    ('图 12　共形校准的可靠性—有效性前沿：全局裕量与 σ 归一化裕量在不同目标覆盖率下的表现',
     '图 12　共形校准的可靠性—有效性前沿（横轴为整帧失败率 %，纵轴为有效吞吐 bit/复符号）：全局裕量与 σ 归一化裕量在不同目标覆盖率下的表现'),
]
cnt = 0
for p in d.paragraphs:
    t = p.text; t2 = t
    for a, b in REPL:
        t2 = t2.replace(a, b)
    if t2 != t:
        st(p, t2); cnt += 1
print('✓ 图注修改', cnt, '段')

# ③ 表头单位
for tb in d.tables:
    h = [c.text.strip() for c in tb.rows[0].cells]
    if h[0] == '策略' and '报废率/%' in ' '.join(h) and h[1] == '总体':
        c = tb.rows[0].cells[1]
        for r in list(c.paragraphs[0].runs):
            r._element.getparent().remove(r._element)
        c.paragraphs[0].add_run('总体/(bit/复符号)')
        print('✓ 表3 表头补单位')
    if h[0] == '档位' and '有效吞吐' in h:
        i = h.index('有效吞吐')
        c = tb.rows[0].cells[i]
        for r in list(c.paragraphs[0].runs):
            r._element.getparent().remove(r._element)
        c.paragraphs[0].add_run('有效吞吐/(bit/复符号)')
        print('✓ 表7 表头补单位')

d.save(P)
t_all = '\n'.join(p.text for p in docx.Document(P).paragraphs)
print('\n残留检查:')
for k in ['r_FEC', 'R_ach', 'η_c']:
    print(f'  {k}: {t_all.count(k)}')
