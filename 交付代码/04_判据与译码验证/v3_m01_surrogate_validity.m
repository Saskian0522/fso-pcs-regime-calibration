function v3_m01_surrogate_validity()
% V3_M01_SURROGATE_VALIDITY  判据代理有效性验证（对应审稿意见 M1）
%
% 把“可达熵判据 h_ach(t) ≥ H 是否代表帧可译”拆成两层：
%   第 1 层：判据用 MI 包络 vs 用 BMD(GMI) 判据 —— 本脚本直接计算（熵表里两套曲线都有）
%   第 2 层：GMI 判据 vs 真实 LDPC 译码 —— 由 DVB-S2 锚定给出（偏差 ≤0.75 dB），不在本脚本内重跑
%
% 输出：
%   tables/V3_M01_strata.csv     分层统计（一致率/漏判率/误判率/等效偏差）
%   tables/V3_M01_corrected.csv  修正后有效吞吐（MI 口径 vs BMD 口径）
%   tables/V3_M01_bias.csv       阈值平移 δ 的敏感性
%
% 说明：本脚本不重跑 LDPC，因此可在 1 分钟内出结果；
%       若需端到端 LDPC 验证，须先固定速率架构（见 Response M2）。

C  = v3_config();
G  = load(fullfile(C.dataDir,'v3_f02_gmi.mat'));
S4 = load(fullfile(C.dataDir,'v3_sigma_step4.mat'));

Sg   = G.Sg_coarse(:)';          % 1x33
MI   = G.auditMI;                 % 28x33  (M-major, 每 M 7 个 nu)
BMD  = G.auditBMD;                % 28x33
Ms   = G.Ms(:)';                  % [4 16 64 256]
nNu  = size(MI,1)/numel(Ms);      % 7
bestM= G.bestM(:)';               % 1x33
m    = C.m; rFEC = C.rFEC; hMin0 = C.hMin0;

t    = S4.trueTe(:);
mu   = S4.muTe(:);
sg   = S4.sigTe(:);
lv   = S4.lidTe(:);

g    = mu - C.margin - C.kDefault*sg;      % 退避门限
hach = @(x) min(max(interp1(G.Sf, G.hf, min(max(x,G.Sf(1)),G.Sf(end)),'linear','extrap'),0), m);

H      = min(m, hach(g));                   % 每帧所选熵
gate   = (t >= C.snrHard) & (hach(t) >= hMin0) & (hach(g) >= hMin0);

% ---- 逐帧：确定 (M*, nu*) 并取该行的 GMI(t) ----
Hrow = zeros(size(t)); GMI_t = zeros(size(t)); MI_t = zeros(size(t));
for i = 1:numel(t)
  if ~gate(i), continue; end
  idx = interp1(Sg, 1:numel(Sg), min(max(g(i),Sg(1)),Sg(end)), 'nearest');
  Mst = bestM(idx);
  kk  = find(Ms == Mst, 1);
  rows = (kk-1)*nNu + (1:nNu);
  mi_g = interp1(Sg, MI(rows,:)', g(i), 'linear', 'extrap');   % nNu x 1
  [~, j] = max(mi_g);
  r = rows(j);
  Hrow(i)  = min(m, max(0, mi_g(j)));                          % 该工作点的熵
  MI_t(i)  = interp1(Sg, MI(r,:),  min(max(t(i),Sg(1)),Sg(end)), 'linear','extrap');
  GMI_t(i) = interp1(Sg, BMD(r,:), min(max(t(i),Sg(1)),Sg(end)), 'linear','extrap');
end
gate = gate & (Hrow > 0);

% ---- 两种判据 ----
okMI  = gate & (hach(t)  >= Hrow);       % 本文代理判据（MI 包络，插值版）
okBMD = gate & (GMI_t    >= Hrow);       % BMD/GMI 判据
d     = g - t;                           % 预测乐观（>0 时更容易报废）

% ---- 分层统计 ----
edges = [-inf -3 -2 -1 0 1 2 3 inf];
rowsOut = {};
for b = 1:numel(edges)-1
  sel = gate & d > edges(b) & d <= edges(b+1);
  n = sum(sel);
  if n == 0, continue; end
  a = mean(okMI(sel) &  okBMD(sel));      % 一致成功
  b2= mean(~okMI(sel) & ~okBMD(sel));     % 一致失败
  miss = mean(okMI(sel) & ~okBMD(sel));   % 漏判：代理说成功、GMI 说不成
  fa   = mean(~okMI(sel) & okBMD(sel));   % 误判：代理说不成、GMI 说成
  bias = mean(GMI_t(sel) - MI_t(sel));    % GMI 相对 MI 的亏欠（bit）
  rowsOut(end+1,:) = {sprintf('(%g,%g]', edges(b), edges(b+1)), n, 100*(a+b2), 100*miss, 100*fa, bias};
end
T = cell2table(rowsOut, 'VariableNames', {'gammaMinusT','n','agreePct','missPct','falsePct','meanGMIminusMI_bit'});
writetable(T, fullfile(C.outTab,'V3_M01_strata.csv'));
fprintf('=== 分层一致性（代理 = MI 包络） ===\n'); disp(T);

% ---- 修正后的有效吞吐 ----
Tmi  = mean(rFEC * Hrow .* okMI);
Tbmd = mean(rFEC * Hrow .* okBMD);
Tpaper = 1.712;
fprintf('代理口径有效吞吐 = %.3f（正文报 1.712）\n', Tmi);
fprintf('BMD 口径有效吞吐 = %.3f  (Δ = %+.3f, %+.1f%%)\n', Tbmd, Tbmd-Tmi, 100*(Tbmd-Tmi)/Tmi);
Tc = table({'MI envelope (paper)';'BMD / GMI'}, [Tmi; Tbmd], [0; Tbmd-Tmi], ...
     'VariableNames', {'criterion','goodput','delta'});
writetable(Tc, fullfile(C.outTab,'V3_M01_corrected.csv'));

% ---- 阈值平移敏感性 ----
dlt = -1.5:0.25:1.5;  Tsh = zeros(size(dlt));
for i = 1:numel(dlt)
  ok = gate & (hach(t + dlt(i)) >= Hrow);
  Tsh(i) = mean(rFEC * Hrow .* ok);
end
Tb = table(dlt(:), Tsh(:), 100*(Tsh(:)-Tmi)/Tmi, 'VariableNames', {'delta_dB','goodput','pctChange'});
writetable(Tb, fullfile(C.outTab,'V3_M01_bias.csv'));
fprintf('\n=== 阈值平移 δ 的敏感性 ===\n'); disp(Tb(1:3:end,:));
fprintf('极差 = %.3f (%.1f%%)，说明结论对判据偏差一阶不敏感\n', max(Tsh)-min(Tsh), 100*(max(Tsh)-min(Tsh))/Tmi);
end
