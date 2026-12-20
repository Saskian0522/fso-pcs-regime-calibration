# -*- coding: utf-8 -*-
"""v2：先算映射再改，一次完成 ① 公式引用 ② 文献重编号。"""
import re
import docx
from docx.oxml.ns import qn

P = r"D:\ZK-GRU-FSO\stage1\matlab\期刊仿真_物理金标准\交付代码\基于帧级GRU预测的不确定度感知FSO-PCS连续速率自适应_定稿_20261124.docx"
BAK = r"D:\ZK-GRU-FSO\stage1\matlab\期刊仿真_物理金标准\交付代码\_bak_before_refs.docx"
import shutil
shutil.copyfile(BAK, P)
d = docx.Document(P)


def rewrite(p, text):
    rpr = p.runs[0]._element.find(qn('w:rPr')) if p.runs else None
    for r in list(p.runs):
        r._element.getparent().remove(r._element)
    run = p.add_run(text)
    if rpr is not None:
        run._element.insert(0, rpr.__deepcopy__(True))


# ---------- 先算映射（在未修改的正文上） ----------
ps = d.paragraphs
body_end = next(i for i, x in enumerate(ps) if x.text.strip().startswith('参考文献'))
body_text = "\n".join(x.text for x in ps[:body_end])
PAT = re.compile(r"\[(\d+)\](?:\s*[–\-]\s*\[?(\d+)\]?)?")
nums = []
for m in PAT.finditer(body_text):
    nums.append(int(m.group(1)))
    if m.group(2):
        nums.extend(range(int(m.group(1)) + 1, int(m.group(2)) + 1))
seq = []
for n in nums:
    if n not in seq:
        seq.append(n)
missing = [i for i in range(1, 36) if i not in seq]
print('引用覆盖:', len(seq), '缺失:', missing)
assert not missing and len(seq) == 35
mp = {old: i + 1 for i, old in enumerate(seq)}
print('需移动的编号:', sum(1 for o in mp if mp[o] != o), '/ 35')


def rep(m):
    a = int(m.group(1))
    if m.group(2):
        b = int(m.group(2))
        news = [mp[k] for k in range(a, b + 1)]
        if news == list(range(news[0], news[0] + len(news))):
            return f'[{news[0]}]–[{news[-1]}]'
        return ','.join(f'[{x}]' for x in news)
    return f'[{mp[a]}]'


# ---------- 正文：文献号 + 公式引用 ----------
EQ = [
    ("强度以平面波相干直径 r₀ 表征：", "强度以平面波相干直径 r₀ 表征（式 (1)–(2)）："),
    ("进而得逐帧等效 SNR：", "进而得逐帧等效 SNR（式 (3)–(4)）："),
    ("熵随成形参数ν连续变化：", "熵随成形参数 ν 连续变化（式 (5)）："),
    ("互信息（MI）与比特度量互信息（GMI）为：", "互信息（MI）与比特度量互信息（GMI）为（式 (6)–(7)）："),
    ("控制信息流[31],[32]：", "控制信息流（式 (10)–(11)）[31],[32]："),
    ("度量精度[35]：", "度量精度（式 (12)–(13)）[35]："),
    ("帧交付指示定义为：", "帧交付指示定义为（式 (14)–(16)）："),
]

n_cite = 0
for p in d.paragraphs[:body_end]:
    t = p.text
    if not t.strip():
        continue
    new = PAT.sub(rep, t)
    if new != t:
        rewrite(p, new)
        n_cite += 1
print('正文重编号段落:', n_cite)

# 公式引用（在重编号之后做，用新的引用号）
for old, new in EQ:
    done = False
    for p in d.paragraphs[:body_end]:
        if old in p.text:
            rewrite(p, p.text.replace(old, new))
            done = True
            print('  式引用', 'OK ' if done else '✗', old[:20])
            break
    if not done:
        print('  式引用 ✗', old[:24])

# ---------- 参考文献重排 ----------
ps = d.paragraphs
i_ref = next(i for i, x in enumerate(ps) if x.text.strip().startswith('参考文献'))
refparas = []
for x in ps[i_ref + 1:]:
    m = re.match(r'^\s*\[(\d+)\]', x.text.strip())
    if m:
        refparas.append((int(m.group(1)), x))
print('条目数:', len(refparas))
assert len(refparas) == 35
byold = {n: x for n, x in refparas}
anchor = refparas[0][1]._p.getparent()
for n, x in refparas:
    anchor.remove(x._p)
cur = ps[i_ref]._p
for old in sorted(byold, key=lambda o: mp[o]):
    x = byold[old]
    rewrite(x, re.sub(r'^\s*\[\d+\]', f'[{mp[old]}]', x.text.strip(), count=1))
    cur.addnext(x._p)
    cur = x._p

d.save(P)
print('saved')
