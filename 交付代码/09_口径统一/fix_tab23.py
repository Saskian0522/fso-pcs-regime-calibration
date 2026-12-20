# -*- coding: utf-8 -*-
"""表 3 拆分失败构成（报废/未发/合计）；表 2 加非单调性说明。"""
import sys, os, copy
import numpy as np
import pandas as pd
import docx
from docx.oxml.ns import qn

sys.path.insert(0, r"D:\ZK-GRU-FSO\stage1\matlab\期刊仿真_物理金标准\交付代码\09_口径统一")
import rerun_v4 as R
R.KDEF = 1.5

V3 = r"D:\ZK-GRU-FSO\stage1\matlab\期刊仿真_物理金标准\修改V3"
G = R.loadmat(os.path.join(V3, 'data', 'v3_f02_gmi.mat'))
CFG = pd.read_csv(os.path.join(V3, 'tables', 'V3_F02_configs.csv'))
S4 = R.loadmat(os.path.join(V3, 'data', 'v3_sigma_step4.mat'))
Sg = G['Sg_coarse'].ravel(); MI = G['auditMI']
Hh = CFG.H_target.values; Mv = CFG.M.values
RS = Hh - (1 - 5/6) * np.log2(Mv)
t = S4['trueTe'].ravel() + 5; mu = S4['muTe'].ravel() + 5
sg = S4['sigTe'].ravel(); pe = S4['persTe'].ravel() + 5
GRID = np.arange(-6, 26.0001, 0.05)
FINE = np.vstack([np.interp(GRID, Sg, MI[i]) for i in range(len(Hh))])
feas = FINE >= RS[:, None]
RACH = np.where(feas, RS[:, None], 0.0).max(axis=0)
BEST = np.where(feas, RS[:, None], -np.inf).argmax(axis=0)
rows_u = {Mx: np.where((Mv == Mx) & (np.isclose(Hh, np.log2(Mx))))[0][0] for Mx in (4, 16, 64, 256)}
CAND = [(Mx, r, r*np.log2(Mx), rows_u[Mx]) for Mx in (4,16,64,256) for r in (1/2,2/3,3/4,5/6)]


def split_cont(gam):
    nw = nf = 0
    for i in range(len(t)):
        j = int(np.clip(round((gam[i]+6)/0.05), 0, len(GRID)-1))
        if RACH[j] <= 0:
            nf += 1; continue
        c = BEST[j]
        if not (t[i] >= R.HARD and np.interp(t[i], Sg, MI[c]) + 1e-9 >= RS[c]):
            nw += 1
    n = len(t)
    return 100*nw/n, 100*nf/n, 100*(nw+nf)/n


def split_mcs(gam):
    nw = nf = 0
    for i in range(len(t)):
        best = None
        for Mx, r, Rm, row in CAND:
            if np.interp(gam[i], Sg, MI[row]) + 1e-9 >= Rm and (best is None or Rm > best[0]):
                best = (Rm, row)
        if best is None:
            nf += 1; continue
        Rm, row = best
        if not (t[i] >= R.HARD and np.interp(t[i], Sg, MI[row]) + 1e-9 >= Rm):
            nw += 1
    n = len(t)
    return 100*nw/n, 100*nf/n, 100*(nw+nf)/n


VAL = {
    '固定速率': split_cont(np.full_like(t, 13.0)),
    'Persistence': split_cont(pe - R.MARGIN),
    'GRU 点预测': split_cont(mu - R.MARGIN),
    '离散 MCS（同预测，未退避）': split_mcs(mu - R.MARGIN),
    '离散 MCS（同预测，含退避）': split_mcs(mu - R.MARGIN - R.KDEF*sg),
    'GRU+退避 (k=1.5)': split_cont(mu - R.MARGIN - R.KDEF*sg),
    'Genie（上界）': split_cont(t),
}
for k, v in VAL.items():
    print(f'{k:24s} 报废 {v[0]:5.1f}  未发 {v[1]:5.1f}  合计 {v[2]:5.1f}')

P = r"D:\ZK-GRU-FSO\stage1\matlab\期刊仿真_物理金标准\交付代码\基于帧级GRU预测的不确定度感知FSO-PCS连续速率自适应_定稿_20261124.docx"
d = docx.Document(P)


def st(p, tx):
    rpr = p.runs[0]._element.find(qn('w:rPr')) if p.runs else None
    for r in list(p.runs):
        r._element.getparent().remove(r._element)
    run = p.add_run(tx)
    if rpr is not None:
        run._element.insert(0, rpr.__deepcopy__(True))


tb = d.tables[2]
# 在“报废率/%”列后插入一列“未发率/%”
for row in tb.rows:
    cells = row.cells
    src = cells[2]._tc
    new = copy.deepcopy(src)
    src.addnext(new)
# 表头
hdr = tb.rows[0].cells
st(hdr[2].paragraphs[0], '报废率/%')
st(hdr[3].paragraphs[0], '未发率/%')
st(hdr[4].paragraphs[0], '失败率/%')
# 数据行
for row in tb.rows[1:]:
    c0 = row.cells[0].text.strip()
    key = next((k for k in VAL if k.replace('（','(').replace('）',')') in c0.replace('（','(').replace('）',')') or k in c0 or c0 in k), None)
    if key is None:
        # 用前缀匹配
        for k in VAL:
            if k.split('（')[0].split(' ')[0] in c0:
                key = k; break
    if key is None:
        print('  未匹配行:', c0); continue
    a, b, c = VAL[key]
    st(row.cells[2].paragraphs[0], '%.1f' % a)
    st(row.cells[3].paragraphs[0], '%.1f' % b)
    st(row.cells[4].paragraphs[0], '%.1f' % c)

# 表 2 加注
for p in d.paragraphs:
    if p.text.strip().startswith('分档 RMSE 非单调'):
        add = ('需注意，该非单调性是时间尺度设定的结果而非物理规律：极强档为维持 Tframe/τc ≤ 1 而将等效风速'
               '降至 0.059 m/s，衰落因此更平缓；若改用固定风速（第 IV-C 节、图 11），ρ₁ 随湍流增强而下降，'
               'RMSE 将恢复单调递增。')
        if '该非单调性是时间尺度设定的结果' not in p.text:
            st(p, p.text + add)
            print('  表2 段已加注')
        break

d.save(P)
print('saved')
print([[c.text for c in r.cells] for r in docx.Document(P).tables[2].rows])
