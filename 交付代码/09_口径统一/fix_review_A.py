# -*- coding: utf-8 -*-
"""修正 A1-A4 + B 排版 + D1 + E。"""
import re
import docx
from docx.oxml.ns import qn

P = r"D:\ZK-GRU-FSO\stage1\matlab\期刊仿真_物理金标准\交付代码\基于帧级GRU预测的不确定度感知FSO-PCS连续速率自适应20261127.docx"
d = docx.Document(P)


def st(p, t):
    rpr = p.runs[0]._element.find(qn('w:rPr')) if p.runs else None
    for r in list(p.runs):
        r._element.getparent().remove(r._element)
    run = p.add_run(t)
    if rpr is not None:
        run._element.insert(0, rpr.__deepcopy__(True))


# ---------- A4：清除高亮 ----------
hl = 0
for p in d.paragraphs:
    for r in p.runs:
        rpr = r._element.find(qn('w:rPr'))
        if rpr is None:
            continue
        h = rpr.find(qn('w:highlight'))
        if h is not None and h.get(qn('w:val')) not in (None, 'none'):
            rpr.remove(h); hl += 1
print('✓ 清除高亮', hl)

# ---------- A1：三点→四点 ----------
NEW15 = ('综上，现有研究存在四点不足：其一，时间尺度错配；其二，决策粒度粗，离散档位无法兑现连续速率增益；'
         '其三，忽略预测不确定度——PCS 下选熵高于信道可支撑值时，损失是整帧报废而非误码率微增；'
         '其四，评价口径不统一，可达熵多采用香农近似加手调系数，且数据按帧随机切分导致序列泄漏[25]。')
for p in d.paragraphs:
    if p.text.strip().startswith('综上目前的研究存在三点不足'):
        st(p, NEW15); print('✓ A1 四点不足'); break

# ---------- 文本替换表 ----------
REPL = [
    # A2 / D1
    ('（80.1%→83.7%）', '（80.1%→89.6%）'),
    ('Tframe/τc ≪ 1', 'Tframe/τc < 1'),
    # A3 实测 → 数值/仿真
    ('实测可达熵表', '数值可达熵表'),
    ('DVB-S2 LDPC 实测门限', 'DVB-S2 LDPC 译码门限'),
    ('以实测锚定的 BMC-MC 熵表', '以仿真锚定的 BMC-MC 熵表'),
    ('判据较实测门限乐观', '判据较译码门限乐观'),
    ('实测门限为', '译码门限为'),
    # B 排版
    ('在IM/DD', '在 IM/DD'),
    ('分布匹配[8] 已使', '分布匹配[8]已使'),
    ('映射为  Maxwell–Boltzmann （MB）', '映射为 Maxwell–Boltzmann（MB）'),
    ('即win的值为 3.8 mm', '即入射束腰为 3.8 mm'),
    ('，值为+1.00', '，值为 +1.00'),
    ('H = 8 ，', 'H = 8，'),
    ('该增益在完整 PAS 译码、等可靠性条件下为 +22.9%',
     '连续速率成形相对限幅 MCS 的增益，在完整 PAS 译码、等可靠性条件下为 +22.9%'),
    # E 英文术语
    ('reachable-entropy table', 'achievable-entropy table'),
]
cnt = 0
for p in d.paragraphs:
    t = p.text; t2 = t
    for a, b in REPL:
        t2 = t2.replace(a, b)
    if t2 != t:
        st(p, t2); cnt += 1
print('✓ 文本替换段落', cnt)
d.save(P)
print('saved')
