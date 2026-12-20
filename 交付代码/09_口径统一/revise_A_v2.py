# -*- coding: utf-8 -*-
"""按外部评审意见修改 A 版：物理依据段、覆盖率口径、未来工作矛盾、参考文献。"""
import os
import copy
import shutil
import docx
from docx.oxml.ns import qn
from docx.text.paragraph import Paragraph

B = r"D:\ZK-GRU-FSO\stage1\matlab\期刊仿真_物理金标准\交付代码"
SRC = os.path.join(B, "基于帧级GRU预测的不确定度感知FSO-PCS连续速率自适应20261203_A版_共形工作点.docx")
DST = os.path.join(B, "基于帧级GRU预测的不确定度感知FSO-PCS连续速率自适应20261203_A2版_评审修订.docx")
shutil.copy2(SRC, DST)
d = docx.Document(DST)


def st(p, t):
    rpr = p.runs[0]._element.find(qn('w:rPr')) if p.runs else None
    for r in list(p.runs):
        r._element.getparent().remove(r._element)
    run = p.add_run(t)
    if rpr is not None:
        run._element.insert(0, rpr.__deepcopy__(True))


# ---------- ① 引言补物理依据段 ----------
PHYS = ('大气湍流不仅引起接收光强的随机闪烁，还会使接收信道呈现明显的时间相关衰落。已有实验研究通过连续采集 '
        'FSO 接收光强，验证了湍流条件下光强时间序列的相关性，并用以时间相关的 Gamma–Gamma 模型拟合实测数据[38]；'
        '基于 Taylor 冻结流假设，湍流涡旋可近似视为随风横向平移的随机结构，从而形成具有特定时间协方差与衰落'
        '持续时间的接收信号[3],[39]；衰落持续时间与衰落频率的统计亦已被系统分析[39]，并被用于高速链路的'
        '链路自适应设计[40]。在数字通信系统中，当信道时间相关尺度与帧周期相当时，接收光强及其对应的等效信噪比'
        '会在相邻帧之间发生显著变化。因此本文以帧为时间采样单元，研究湍流引起的帧级等效信噪比波动及其可预测性，'
        '并进一步考察预测误差对 PCS 速率选择与整帧译码可靠性的影响。需要强调，本文的帧级等效信噪比由相位屏、'
        '单模光纤耦合效率与等效噪声模型共同计算得到，属模型驱动的等效信噪比序列，而非实测通信设备的信噪比记录。')
anchor = None
for p in d.paragraphs:
    if p.text.strip().startswith('现有工作沿三条路线'):
        anchor = p; break
assert anchor is not None
tmpl = None
for p in d.paragraphs:
    if len(p.text.strip()) > 300:
        tmpl = p; break
newp = copy.deepcopy(tmpl._p)
for r in newp.findall(qn('w:r')):
    newp.remove(r)
anchor._p.addprevious(newp)
st(Paragraph(newp, tmpl._parent), PHYS)
print('✓ 引言已插入物理依据段')

# ---------- ② 覆盖率口径 ----------
REPL = [
    ('与名义值偏差不超过 3.7 个百分点；而若采用全局裕量 2.32 dB，四档覆盖率将分散在 81.9%–100% 之间，最差档偏差达 18 个百分点。',
     '与名义值偏差不超过 3.7 个百分点；而若采用全局裕量 2.32 dB，四档覆盖率将分散在 81.9%–100% 之间，最差档偏差达 18 个百分点。'
     '需要说明，受独立相位屏实现数量的限制（每档校准仅 4 个独立实现），本文所报覆盖率应理解为**测试集上的经验覆盖率**，'
     '而非经典 split conformal 意义下具有分布无关有限样本保证的覆盖率：一方面，同一实现内经滑动窗构造的 54 个样本高度相关，'
     '不能视为可交换样本；另一方面，独立校准单位仅为 4 个，标准分位数索引已超出可用单位数。'
     '因此该结果刻画的是分档校准在实际数据上的有效性，严格的条件覆盖保证需在更多独立实现上另行验证（见第 V 节）。'),
    ('分档共形退避的有效吞吐为 3.015 bit/复符号、整帧失败率 16.0%',
     '按上述经验分位数标定后，分档退避的有效吞吐为 3.015 bit/复符号、整帧失败率 16.0%'),
    ('E. 共形校准与分档退避', 'E. 分档可靠性校准与风险约束'),
    # ③ 未来工作矛盾
    ('算法层面，拟引入分位数回归或共形预测（Conformal Prediction）替代多种子集成以获得天然校准的预测下界，',
     '算法层面，本文已初步引入按湍流档分组的共形校准，并验证其对帧级预测下界与退避策略的改善作用；'
     '受独立信道实现数量与时间相关样本交换性假设的限制，现有结果主要体现为经验覆盖率校准。'
     '后续将通过增加独立湍流实现、引入块级（block/cluster）共形校准与在线分布漂移检测，'
     '进一步验证不同湍流条件下的覆盖稳定性与可靠性保证；并可进一步引入分位数回归以获得条件分位数，'),
]
cnt = 0
for p in d.paragraphs:
    t = p.text; t2 = t
    for a, b in REPL:
        t2 = t2.replace(a, b)
    if t2 != t:
        st(p, t2); cnt += 1
print('✓ 文本修订段落', cnt)

# ---------- ④ 追加参考文献 ----------
refs = [p for p in d.paragraphs if p.text.strip().startswith('[37]')]
if refs:
    last = refs[0]
    for txt in [
        '[38] D. Pernice, M. B. Andrés, F. R. Ruiz, et al., “Indoor free space optics link under the weak turbulence regime: measurements and model validation,” IET Commun., vol. 9, no. 17, pp. 2108–2114, 2015.',
        '[39] Z. Chen, S. Yu, T. Wang, et al., “Effects of source spatial partial coherence on temporal fade statistics of irradiance flux in free-space optical links through atmospheric turbulence,” Opt. Express, vol. 21, no. 24, pp. 29731–29743, 2013.',
        '[40] “Improved Markov models for terrestrial free-space optical links,” IET Optoelectron., vol. 9, no. 5, pp. 219–227, 2015.']:
        np_ = copy.deepcopy(last._p)
        for r in np_.findall(qn('w:r')):
            np_.remove(r)
        last._p.addnext(np_)
        par = Paragraph(np_, last._parent); st(par, txt); last = par
    print('✓ 已追加 [38]-[40]')

d.save(DST)
print('✓ 新稿:', os.path.basename(DST))
d2 = docx.Document(DST)
import re
print('图', len(d2.inline_shapes), '表', len(d2.tables), '段', len(d2.paragraphs),
      '参考文献', sum(1 for p in d2.paragraphs if re.match(r'^\[\d+\]', p.text.strip())))
