# -*- coding: utf-8 -*-
"""压缩参考文献：删 11 条外围文献，重编号 1-29。"""
import docx
import re
from docx.oxml.ns import qn

P = r"D:\ZK-GRU-FSO\stage1\matlab\期刊仿真_物理金标准\交付代码\2区基于帧级GRU预测的不确定度感知FSO-PCS连续速率自适应20261203_A4版_二区修订.docx"
d = docx.Document(P)
DROP = {4, 13, 20, 21, 22, 23, 24, 25, 26, 27, 31}


def st(p, t):
    rpr = p.runs[0]._element.find(qn('w:rPr')) if p.runs else None
    for r in list(p.runs):
        r._element.getparent().remove(r._element)
    run = p.add_run(t)
    if rpr is not None:
        run._element.insert(0, rpr.__deepcopy__(True))


# ---------- ① 正文删除外围引用与非核心从句 ----------
EDIT = [
    ('这些损伤集中表现为等效信噪比（SNR）的帧级深幅起伏[4]。',
     '这些损伤集中表现为等效信噪比（SNR）的帧级深幅起伏。'),
    ('衰落持续时间与衰落频率的统计亦已被系统分析[12]，并被用于高速链路的链路自适应设计[13]。',
     '衰落持续时间与衰落频率的统计亦已被系统分析[12]。'),
    ('检测[20]–[22]与波前补偿[23],[24]属不同研究方向，射频领域“预测与不确定度结合”的范式[25]–[27]亦未在 FSO-PCS 闭环中验证。',
     ''),
    ('波形级（多载波）处理[31]建模', '波形级（多载波）处理建模'),
]
cnt = 0
for p in d.paragraphs:
    t = p.text; t2 = t
    for a, b in EDIT:
        t2 = t2.replace(a, b)
    if t2 != t:
        st(p, t2); cnt += 1
print('正文编辑段落', cnt)

# ---------- ② 删除被剔除的文献段落 ----------
removed = []
for p in list(d.paragraphs):
    m = re.match(r'^\[(\d+)\]', p.text.strip())
    if m and int(m.group(1)) in DROP:
        removed.append(int(m.group(1)))
        p._p.getparent().remove(p._p)
print('删除文献', sorted(removed), len(removed))

# ---------- ③ 重编号 ----------
surv = [n for n in range(1, 41) if n not in DROP]
MAP = {old: i+1 for i, old in enumerate(surv)}


def rep(m):
    a = int(m.group(1))
    if m.group(2) is not None:
        b = int(m.group(2))
        nums = [MAP[n] for n in range(a, b+1) if n in MAP]
        if not nums:
            return ''
        if len(nums) == 1:
            return '[%d]' % nums[0]
        if nums[-1]-nums[0] == len(nums)-1:
            return '[%d]–[%d]' % (nums[0], nums[-1])
        return ','.join('[%d]' % x for x in nums)
    return '[%d]' % MAP[a] if a in MAP else ''


c2 = 0
for p in d.paragraphs:
    t = p.text
    if not t.strip():
        continue
    t2 = re.sub(r'\[(\d+)\](?:\s*[–—-]\s*\[(\d+)\])?', rep, t)
    if t2 != t:
        st(p, t2); c2 += 1
print('重编号段落', c2)

d.save(P)
d2 = docx.Document(P)
nums = [int(re.match(r'^\[(\d+)\]', p.text.strip()).group(1)) for p in d2.paragraphs
        if re.match(r'^\[\d+\]', p.text.strip())]
print('文献数', len(nums), '编号连续:', nums == list(range(1, len(nums)+1)))
t = '\n'.join(p.text for p in d2.paragraphs)
print('残留 [40] 等超界引用:', len(re.findall(r'\[(4[0-9]|[3-9][0-9])\]', t)))
