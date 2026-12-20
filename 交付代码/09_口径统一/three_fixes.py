# -*- coding: utf-8 -*-
"""三件事：① 插入标称 SNR 扫描小节与图 12；② 表 1 补 Cn²/σ_R²；③ 统一 τc 口径。"""
import copy
import docx
from docx.oxml.ns import qn
from docx.shared import Inches
from docx.text.paragraph import Paragraph

PATH = r"D:\ZK-GRU-FSO\stage1\matlab\期刊仿真_物理金标准\交付代码\修改R公式_已对齐V4_20261124_r2.docx"
FIG = r"D:\ZK-GRU-FSO\stage1\matlab\期刊仿真_物理金标准\交付代码\09_口径统一\结果_V4_30dB\figs_final\FigSNRsweep_V4.png"
d = docx.Document(PATH)


def is_img(p):
    return p._p.find('.//' + qn('a:blip')) is not None


def set_text(p, text):
    assert not is_img(p)
    runs = p.runs
    rpr = runs[0]._element.find(qn('w:rPr')) if runs else None
    for r in list(runs):
        r._element.getparent().remove(r._element)
    run = p.add_run(text)
    if rpr is not None:
        run._element.insert(0, rpr.__deepcopy__(True))


# ---------- ② 表 1：补 L / Cn² / σ_R² ----------
tb = d.tables[0]
anchor_row = None
for row in tb.rows:
    if row.cells[1].text.strip().startswith('相干直径'):
        anchor_row = row
        break
NEW_ROWS = [
    ['湍流信道', '等效链路长度 L（仅用于 Cn² 换算）', '1 km（水平路径）'],
    ['湍流信道', '等效 Cn²（弱/中/强/极强）',
     '9.8×10⁻¹⁴ / 9.8×10⁻¹³ / 4.5×10⁻¹² / 1.4×10⁻¹¹ m⁻²ᐟ³'],
    ['湍流信道', 'Rytov 方差 σ_R²（四档）', '1.9 / 20 / 90 / 286'],
]
tpl = copy.deepcopy(anchor_row._tr)
cur = anchor_row._tr
for vals in NEW_ROWS:
    tr = copy.deepcopy(tpl)
    cur.addnext(tr)
    cur = tr
    row = None
    for r in tb.rows:
        if r._tr is tr:
            row = r
    for j, v in enumerate(vals):
        set_text(row.cells[j].paragraphs[0], v)

# ---------- ③ τc 口径统一 ----------
for p in d.paragraphs:
    if p.text.strip().startswith('需要说明帧级决策的时间尺度前提'):
        set_text(p, (
            '需要说明帧级决策的时间尺度前提。帧级预测成立的条件是信道在一个帧周期内近似不变，即 Tframe/τc ≪ 1；'
            '由 τc ≈ r₀/v 可得等价条件 v ≪ r₀/Tframe。本文四档按 τc = r₀/v 标定等效风速为 0.50/0.20/0.10/0.059 m/s，'
            '对应设计相干时间 40/25/20/17 ms（Tframe = 16.7 ms），即 Tframe/τc 的设计值为 0.42/0.67/0.83/0.98。'
            '实际生成的信道再以帧域一阶自相关的 1/e 判据实测，得到 τc 为 1.7/2.9/3.9/4.1 帧，对应 Tframe/τc = '
            '0.59/0.34/0.26/0.24（表 1）。两种估计量级一致且均满足 Tframe/τc < 1，本文后续统一以实测值为准。'
            '若改为固定风速而仅增大湍流强度，则 τc ∝ r₀ 随之缩短、Tframe/τc 将超过 1，帧级预测的前提不再成立；'
            '第 IV-E 节给出该边界的定量结果。'))
        print('τc 段落已改写')
        break

# 表 5 表头注明“设计值”
for row in d.tables[4].rows:
    if row.cells[1].text.strip() == 'Tframe/τc':
        set_text(row.cells[1].paragraphs[0], 'Tframe/τc（设计值）')

# ---------- ① 新增 §IV-F ----------
h_v = None
for p in d.paragraphs:
    if p.text.strip().startswith('V. 讨论与结论'):
        h_v = p
        break

cap_tpl = None
for p in d.paragraphs:
    if p.text.strip().startswith('图 11　'):
        cap_tpl = p

# 标题：复制一个 Heading 2（用 E 小节标题做模板）
h_e = None
for p in d.paragraphs:
    if p.text.strip().startswith('E. 适用边界'):
        h_e = p
h_new = copy.deepcopy(h_e._p)
for r in h_new.findall(qn('w:r')):
    h_new.remove(r)
h_v._p.addprevious(h_new)
set_text(Paragraph(h_new, h_v._parent), 'F. 标称信噪比的作用范围')

BODY = ('前述结果均在 30 dB 标称下获得。为说明这一工作点的选择不构成对结论的偏好，本节把四档的标称 SNR 同步平移至 '
        '15/20/25/30 dB，其余条件（相位屏、数据集划分、网络、判据、退避系数）全部不变。由于 z-score 归一化与判据'
        '都对 SNR 的常数平移不变，四档共用同一组训练好的网络，无需重训。图 12(a) 给出五种策略的总体吞吐随标称的'
        '变化：退避由 1.937 bit/复符号（15 dB）单调增至 4.929（30 dB），Genie 由 2.417 增至 5.499，二者之差随标称'
        '略有扩大。图 12(b) 给出两个相对指标，其走向恰好相反：相对固定速率的增益由 15 dB 的 +47.4% 降至 30 dB 的 '
        '+41.6%，而相对 Genie 的效率由 80.1% 升至 89.6%。也就是说，30 dB 是“增益”最不利、“效率”最有利的一档，'
        '本文所报 +41.6% 属保守值；若把工作点下放到 15 dB，增益反而更大，但绝对吞吐仅 1.94 bit/复符号。另有一点'
        '值得强调：退避相对点预测的增益只在 25 dB 以上明显（15 dB 时 1.937 对 1.957、20 dB 时二者持平），因为低标称'
        '下链路受功率而非决策支配，退避把本可交付的帧也降了速。这与第 IV-D 节的判据偏差分析一致，都指向同一结论：'
        '退避是决策层的工具，不是功率层的工具。')
pb = copy.deepcopy(cap_tpl._p)
for r in pb.findall(qn('w:r')):
    pb.remove(r)
h_v._p.addprevious(pb)
set_text(Paragraph(pb, h_v._parent), BODY)

# 图 + 图注
pfig = copy.deepcopy(cap_tpl._p)
for r in pfig.findall(qn('w:r')):
    pfig.remove(r)
h_v._p.addprevious(pfig)
Paragraph(pfig, h_v._parent).add_run().add_picture(FIG, width=Inches(6.2))

pc = copy.deepcopy(cap_tpl._p)
for r in pc.findall(qn('w:r')):
    pc.remove(r)
h_v._p.addprevious(pc)
set_text(Paragraph(pc, h_v._parent),
         '图 12　标称信噪比的作用范围：(a) 五种策略的总体吞吐随标称 SNR 的变化；(b) 相对 Genie 的效率与'
         '相对固定速率的增益（双轴，实体为效率、虚线为增益）')

try:
    d.save(PATH)
    print('saved', PATH)
except PermissionError:
    alt = PATH.replace('.docx', '_r3.docx')
    d.save(alt)
    print('原文件占用，已写出', alt)
