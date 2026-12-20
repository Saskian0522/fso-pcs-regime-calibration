# -*- coding: utf-8 -*-
"""合并图 4/5/6、三张新图归位、正文图号同步（内容定位，不依赖索引）。"""
import copy
import docx
from docx.oxml.ns import qn
from docx.text.paragraph import Paragraph

PATH = r"D:\ZK-GRU-FSO\stage1\matlab\期刊仿真_物理金标准\交付代码\修改R公式_已对齐V4_20261124.docx"
d = docx.Document(PATH)
rels = d.part.rels


def is_img(p):
    return p._p.find('.//' + qn('a:blip')) is not None


def img_name(p):
    b = p._p.find('.//' + qn('a:blip'))
    if b is None:
        return None
    rid = b.get(qn('r:embed'))
    return str(rels[rid].target_ref).split('/')[-1] if rid in rels else None


def set_text(p, text):
    assert not is_img(p), 'refuse to overwrite an image paragraph'
    runs = p.runs
    rpr = runs[0]._element.find(qn('w:rPr')) if runs else None
    for r in list(runs):
        r._element.getparent().remove(r._element)
    run = p.add_run(text)
    if rpr is not None:
        run._element.insert(0, copy.deepcopy(rpr))


# ---------- A. 正文图号（先做，纯文本，按内容定位） ----------
SUBS = [
    ('表 3 与图 7 所报均为此量', '表 3 与图 5 所报均为此量'),
    ('（图 4(b)），RMSE 呈非单调', '（表 2），RMSE 呈非单调'),
    ('18 组 (L, H) 消融（图 5）', '18 组 (L, H) 消融（图 4(b)）'),
    ('（图 5(b)）', '（图 4(b)）'),
    ('同族对比（图 6(a)）', '同族对比（图 4(c)）'),
    ('重训 5 个种子（图 6(b)）', '重训 5 个种子（图 4(c)）'),
    ('图 7 给出分档吞吐', '图 5 给出分档吞吐'),
    ('图 8 把每条帧', '图 6 把每条帧'),
    ('结果如图 9', '结果如图 8'),
    ('图 7 中 Persistence', '图 5 中 Persistence'),
]
for a, b in SUBS:
    hit = False
    for p in d.paragraphs:
        if is_img(p) or a not in p.text:
            continue
        set_text(p, p.text.replace(a, b))
        hit = True
    if not hit:
        print('  [warn] 未找到：', a)

# ---------- B. 定位所有图与图注 ----------
caps = {}
imgs = {}
for p in d.paragraphs:
    if is_img(p):
        imgs[img_name(p)] = p
    else:
        t = p.text.strip()
        if t.startswith('图 ') and '　' in t[:5]:
            caps[t.split('　')[0].strip()] = p

# ---------- C. 删旧图 4/5/6 与图 5/6 注 ----------
for k in ('image21.png', 'image22.png', 'image24.png'):
    imgs[k]._p.getparent().remove(imgs[k]._p)
for k in ('图 5', '图 6'):
    caps[k]._p.getparent().remove(caps[k]._p)

# ---------- D. 合并图移到图 4 位置 + 新图注 ----------
cap4 = caps['图 4']
cap4._p.addprevious(imgs['image25.png']._p)
set_text(cap4, '图 4　预测器选型：(a) 五类预测器的总体 RMSE；(b) 18 组 (L, H) 结构消融，'
               '红星为选中的 L2-H8（657 参数）；(c) 等参数量重训对比（5 个种子，误差棒为标准差）')

# ---------- E. 图注改号 ----------
set_text(caps['图 7'], '图 5　分档闭环有效吞吐：柱为按实现的平均值，误差棒为 95% 置信区间')
set_text(caps['图 8'], '图 6　帧级决策图：每点为一条帧（横轴真实 SNR，纵轴发送端选定的净速率），'
                       '黑线为可达上界 R_ach(t)，浅红区为不可达区；绿色交付、红色报废')
set_text(caps['图 9'], '图 8　离散化的二维代价：(a) 仅改变成形熵步长；(b) 步长与最低熵的二维扫描（数值为有效吞吐）')

tpl = copy.deepcopy(caps['图 10']._p)

# ---------- F. 损失分解图：图注紧跟其图 ----------
loss_img = imgs['image28.png']
loss_cap = copy.deepcopy(tpl)
loss_img._p.addnext(loss_cap)
set_text(Paragraph(loss_cap, loss_img._parent),
         '图 7　Genie 差距的分解：交付速率 + 保守损失 + 报废损失 = R_ach(t)；四档堆叠柱，最右为总体')

# ---------- G. 端到端图：移到表 4 之前 + 图注 ----------
cap_t4 = None
for p in d.paragraphs:
    if p.text.strip().startswith('表 4　'):
        cap_t4 = p
a3_img = imgs['image30.png']
cap_t4._p.addprevious(a3_img._p)
a3_cap = copy.deepcopy(tpl)
a3_img._p.addnext(a3_cap)
set_text(Paragraph(a3_cap, a3_img._parent),
         '图 9　端到端 LDPC 对拍：(a) 代理判据与真实译码的逐档成功率；(b) 两种判据下的吞吐'
         '（V4 + 30 dB，892/1080 帧可用，总体一致率 88.3%）')

d.save(PATH)

# ---------- 校验 ----------
d2 = docx.Document(PATH)
rows = []
for p in d2.paragraphs:
    if is_img(p):
        rows.append(('IMG', img_name(p)))
    elif p.text.strip().startswith('图 ') and '　' in p.text[:5]:
        rows.append(('CAP', p.text.strip()[:24]))
print('\n'.join(f'{a:4s} {b}' for a, b in rows))
