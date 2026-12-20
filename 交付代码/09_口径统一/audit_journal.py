# -*- coding: utf-8 -*-
"""按期刊写作规范体检：摘要公式、缩写首现、参考文献引用顺序、标点与图注规范。"""
import re
import docx

P = r"D:\ZK-GRU-FSO\stage1\matlab\期刊仿真_物理金标准\交付代码\基于帧级GRU预测的不确定度感知FSO-PCS连续速率自适应_定稿_20261124.docx"
d = docx.Document(P)
paras = [x.text for x in d.paragraphs]
full = "\n".join(paras)

print("=" * 70)
print("1. 摘要检查")
for tag, key in (("中文摘要", "摘　要："), ("English Abstract", "Abstract:")):
    txt = next((t for t in paras if t.strip().startswith(key)), "")
    body = txt.split("：", 1)[-1] if tag.startswith("中文") else txt.split(":", 1)[-1]
    print(f"\n[{tag}] 字符/词数 ≈ {len(body) if tag.startswith('中文') else len(body.split())}")
    hits = []
    if re.search(r"[=＝]", body):
        hits.append("含等号（公式）")
    if re.search(r"log\s*₂|log2", body):
        hits.append("含 log 表达式")
    if re.search(r"\[[0-9]+\]", body):
        hits.append("含文献引用")
    if re.search(r"图\s?\d|表\s?\d", body):
        hits.append("含图表引用")
    if re.search(r"式\s?\(|公式", body):
        hits.append("含公式引用")
    print("  问题:", "；".join(hits) if hits else "无")
    for m in re.finditer(r".{0,12}[=＝].{0,20}", body):
        print("    →", m.group(0).strip())

print("\n" + "=" * 70)
print("2. 参考文献：正文引用顺序与覆盖率")
nums = []
for m in re.finditer(r"\[(\d+)\](?:\s*[,，–\-]\s*\[?(\d+)\]?)?", full):
    nums.append(int(m.group(1)))
    if m.group(2):
        nums.append(int(m.group(2)))
body_nums = sorted(set(nums))
print("  正文出现编号:", body_nums)
print("  缺失:", [i for i in range(1, 36) if i not in body_nums])
# 顺序检查：按出现顺序去重后是否基本递增
seq = []
for n in nums:
    if n not in seq:
        seq.append(n)
order_bad = [(seq[i], seq[i + 1]) for i in range(len(seq) - 1) if seq[i + 1] < seq[i]]
print("  首次出现顺序:", seq)
print("  逆序处:", order_bad if order_bad else "无")

print("\n" + "=" * 70)
print("3. 缩写首现（前 40 字符内是否给了中文全称）")
abbr = ["FSO", "PCS", "SNR", "GRU", "BMC-MC", "MI", "GMI", "BMD", "LDPC", "DM",
        "CCDM", "PAS", "MB", "AWGN", "SMF", "MAC", "PAM", "CSI", "FER", "MCS", "ACF"]
for a in abbr:
    idx = full.find(a)
    if idx < 0:
        print(f"  {a:8s} 未出现")
        continue
    ctx = full[max(0, idx - 40):idx]
    ok = bool(re.search(r"[（(][^）)]{1,30}[）)]\s*$", ctx)) or "（" in ctx[-30:]
    print(f"  {a:8s} 首现 @{idx:5d} {'有中文全称/括号' if ok else '⚠ 未见全称'}   …{ctx[-32:]}")

print("\n" + "=" * 70)
print("4. 标点与排版")
issues = []
for i, t in enumerate(paras):
    for pat, name in ((r"。。", "重复句号"), (r"，，", "重复逗号"), (r"；；", "重复分号"),
                      (r"\s{2,}", "连续空格"), (r"[，。；：][，。；：]", "标点连用"),
                      (r"\([^)]*[\u4e00-\u9fa5][^)]*\)", "中文括号内夹中文用半角"),
                      (r",[\u4e00-\u9fa5]", "中文前用半角逗号")):
        if re.search(pat, t):
            issues.append((i, name, t[:40]))
for it in issues[:25]:
    print("  ", it)
print("  合计:", len(issues))

print("\n" + "=" * 70)
print("5. 图表引用与出现顺序")
fig_cap = [(i, int(re.search(r"图\s?(\d+)", t).group(1))) for i, t in enumerate(paras)
           if t.strip().startswith("图 ") and "　" in t[:5]]
tab_cap = [(i, int(re.search(r"表\s?(\d+)", t).group(1))) for i, t in enumerate(paras)
           if t.strip().startswith("表 ") and "　" in t[:5]]
print("  图注:", [n for _, n in fig_cap])
print("  表注:", [n for _, n in tab_cap])
for idx, n in fig_cap + tab_cap:
    first = full.find(f"图 {n}") if idx in [i for i, _ in fig_cap] else full.find(f"表 {n}")
    kind = "图" if idx in [i for i, _ in fig_cap] else "表"
    first = full.find(f"{kind} {n}")
    if first < 0 or first > sum(len(paras[k]) + 1 for k in range(idx)):
        print(f"  ⚠ {kind} {n} 在正文中先于其出现")
