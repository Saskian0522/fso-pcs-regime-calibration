# -*- coding: utf-8 -*-
"""按正文首次引用顺序重排参考文献编号。"""
import os
import re
import docx
from docx.oxml.ns import qn
from collections import OrderedDict

B = r"D:\ZK-GRU-FSO\stage1\matlab\期刊仿真_物理金标准\交付代码"
SRC = os.path.join(B, "3区基于帧级GRU预测的不确定度感知FSO-PCS连续速率自适应20261203_A2版_评审修订.docx")
DST = os.path.join(B, "3区基于帧级GRU预测的不确定度感知FSO-PCS连续速率自适应20261203_A3版_文献重编号.docx")
d = docx.Document(SRC)


def st(p, t):
    rpr = p.runs[0]._element.find(qn('w:rPr')) if p.runs else None
    for r in list(p.runs):
        r._element.getparent().remove(r._element)
    run = p.add_run(t)
    if rpr is not None:
        run._element.insert(0, rpr.__deepcopy__(True))


body_pars, ref_pars = [], []
for p in d.paragraphs:
    t = p.text.strip()
    if re.match(r'^\[\d+\]\s', t):
        ref_pars.append(p)
    elif t:
        body_pars.append(p)

# 首次出现顺序
order = OrderedDict()
for p in body_pars:
    t = p.text
    hits = []
    for m in re.finditer(r'\[(\d+)\](?:\s*[–—-]\s*\[(\d+)\])?', t):
        a = int(m.group(1))
        if m.group(2) is not None:
            for n in range(a, int(m.group(2))+1):
                hits.append((m.start(), n))
        else:
            hits.append((m.start(), a))
    for _, n in sorted(hits):
        order.setdefault(n, len(order))
NEW = {old: i+1 for i, old in enumerate(order.keys())}
print('映射（旧->新）:', {k: v for k, v in NEW.items() if k != v})


def fmt(nums):
    """把编号列表压缩成 [a]–[b] / [a],[b] 形式"""
    nums = sorted(set(nums))
    if len(nums) == 1:
        return '[%d]' % nums[0]
    segs = []
    s = nums[0]; prev = nums[0]
    for n in nums[1:]:
        if n == prev+1:
            prev = n; continue
        segs.append((s, prev)); s = n; prev = n
    segs.append((s, prev))
    out = []
    for a, b in segs:
        if a == b:
            out.append('[%d]' % a)
        elif b == a+1:
            out.append('[%d],[%d]' % (a, b))
        else:
            out.append('[%d]–[%d]' % (a, b))
    return ','.join(out)


cnt = 0
for p in body_pars:
    t = p.text
    orig = t
    def _rep(m):
        a = int(m.group(1))
        if m.group(2) is not None:
            b = int(m.group(2))
            return fmt([NEW[n] for n in range(a, b+1) if n in NEW])
        return '[%d]' % NEW[a] if a in NEW else m.group(0)
    t = re.sub(r'\[(\d+)\](?:\s*[–—-]\s*\[(\d+)\])?', _rep, t)
    if t != orig:
        st(p, t); cnt += 1
print('✓ 正文引用重编号段落数', cnt)

# 重排文献表
old_text = {}
for p in ref_pars:
    m = re.match(r'^\[(\d+)\]', p.text.strip())
    old_text[int(m.group(1))] = re.sub(r'^\[\d+\]', '[%d]' % NEW[int(m.group(1))], p.text.strip(), count=1)
for i, p in enumerate(ref_pars):
    for old, pos in order.items():
        if pos == i:
            st(p, old_text[old]); break
print('✓ 文献表已按新序重排')
d.save(DST)

# 校验
d2 = docx.Document(DST)
nums = [int(re.match(r'^\[(\d+)\]', p.text.strip()).group(1)) for p in d2.paragraphs if re.match(r'^\[\d+\]\s', p.text.strip())]
print('新文献编号:', nums[:12], '...', nums[-6:], '连续:', nums == list(range(1, len(nums)+1)))
seq2 = []
for p in d2.paragraphs:
    if re.match(r'^\[\d+\]\s', p.text.strip()):
        continue
    for m in re.finditer(r'\[(\d+)\]', p.text):
        n = int(m.group(1))
        if n not in seq2:
            seq2.append(n)
print('重排后正文顺序前 16:', seq2[:16])
print('是否严格递增:', seq2 == sorted(seq2))
print('✓ 输出:', os.path.basename(DST))
