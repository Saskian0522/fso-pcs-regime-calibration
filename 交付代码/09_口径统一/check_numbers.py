# -*- coding: utf-8 -*-
"""全文数字自洽性核查：表格行和、成功率+失败率、分项加和、增益算术。"""
import re
import docx

P = r"D:\ZK-GRU-FSO\stage1\matlab\期刊仿真_物理金标准\交付代码\2区基于帧级GRU预测的不确定度感知FSO-PCS连续速率自适应20261203_A4版_二区修订.docx"
d = docx.Document(P)
issues = []

# ---------- 表 3：报废率 + 未发率 = 失败率 ----------
for tb in d.tables:
    h = [c.text.strip() for c in tb.rows[0].cells]
    if h and h[0] == '策略' and '报废率/%' in ' '.join(h) and '未发率/%' in ' '.join(h):
        i_waste = next(i for i, x in enumerate(h) if '报废率' in x)
        i_with = next(i for i, x in enumerate(h) if '未发率' in x)
        i_fail = next(i for i, x in enumerate(h) if '失败率' in x)
        for row in tb.rows[1:]:
            name = row.cells[0].text.strip().replace('\n', ' ')
            try:
                w = float(row.cells[i_waste].text.strip())
                u = float(row.cells[i_with].text.strip())
                f = float(row.cells[i_fail].text.strip())
            except ValueError:
                continue
            if abs(w + u - f) > 0.15:
                issues.append(f'[表3] {name}: 报废 {w} + 未发 {u} = {w+u:.1f} ≠ 失败 {f}')
        break

# ---------- 表 5：四档加权 = 总体 ----------
for tb in d.tables:
    h = [c.text.strip() for c in tb.rows[0].cells]
    if h and h[0] == '档位' and '失败率/%' in ' '.join(h):
        j = next(i for i, x in enumerate(h) if '失败率/%' in x)
        rows = [[c.text.strip() for c in r.cells] for r in tb.rows[1:]]
        lv = [r for r in rows if r[0] in ('弱', '中', '强', '极强')]
        tot = [r for r in rows if r[0] == '总体']
        if len(lv) == 4 and tot:
            try:
                avg = sum(float(r[j]) for r in lv) / 4
                t = float(tot[0][j])
                if abs(avg - t) > 0.2:
                    issues.append(f'[表5] 四档失败率均值 {avg:.2f} ≠ 总体 {t}')
            except ValueError:
                pass
        print(f'[表5] 四档失败率均值 = {avg:.2f}, 总体 = {t}')
        break

# ---------- 正文：成功 + 失败 = 100 ----------
for i, p in enumerate(d.paragraphs):
    t = p.text
    m1 = re.search(r'成功占?\s*([\d.]+)%', t)
    m2 = re.search(r'失败占?\s*([\d.]+)%', t)
    if m1 and m2:
        s, f = float(m1.group(1)), float(m2.group(1))
        if abs(s + f - 100) > 0.3:
            issues.append(f'[正文¶{i}] 成功 {s}% + 失败 {f}% = {s+f:.1f} ≠ 100')

# ---------- 正文：未发 + 报废 = 失败 ----------
for i, p in enumerate(d.paragraphs):
    t = p.text
    if '未发' in t and '报废' in t and '失败' in t:
        nums = {k: float(v) for k, v in re.findall(r'(未发|选高报废|报废|失败)(?:（[^）]*）)?\s*([\d.]+)%', t)}
        if '失败' in nums and '未发' in nums and ('选高报废' in nums or '报废' in nums):
            w = nums.get('选高报废', nums.get('报废'))
            s = nums['未发'] + w
            if abs(s - nums['失败']) > 0.3:
                issues.append(f'[正文¶{i}] 未发 {nums["未发"]} + 报废 {w} = {s:.1f} ≠ 失败 {nums["失败"]}')

# ---------- 正文：比率类声明 ----------
CHK = [
    ('2.788', '2.725', 2.3), ('2.788', '2.797', -0.3), ('2.788', '2.052', 35.9),
    ('2.797', '2.052', 36.3), ('2.220', '1.807', 22.9), ('2.418', '2.116', 14.3),
    ('2.832', '2.725', 3.9),
]
print('\n=== 比率核查（供参考）===')
for a, b, claim in CHK:
    calc = 100*(float(a)/float(b)-1)
    flag = 'OK' if abs(calc - claim) < 0.35 else '差异'
    print(f'  {a}/{b}-1 = {calc:+.2f}%  文中声明 {claim:+.1f}%  [{flag}]')

print('\n=== 发现的问题 ===')
if issues:
    for x in issues:
        print('  ⚠', x)
else:
    print('  无 ✅')
