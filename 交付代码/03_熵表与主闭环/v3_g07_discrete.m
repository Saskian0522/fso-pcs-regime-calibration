function v3_g07_discrete()
% V3_G07_DISCRETE  离散 MCS 基线（严格复用主闭环的四类门控）
%
%  发送端规则（与正文一致）：
%    γ_th = μ - m0 - kσ；h_pick = min(m, h_ach(γ_th))
%    连续版：h = h_pick；离散版：h = max{H_d ∈ {2..8} : H_d ≤ h_ach(γ_th)}（无满足者则不发送）
%  帧判据（与正文一致）：
%    成功 ⇔ t ≥ -10 dB 且 h_ach(t) ≥ h_min 且 h_ach(γ_th) ≥ h_min 且 h ≤ h_ach(t)
%  净速率 = h · r_FEC（成功帧），否则 0。

C  = v3_config();
G2 = load(fullfile(C.dataDir,'v3_f02_gmi.mat'));
hach = @(s) min(max(interp1(G2.Sf, G2.hf, min(max(s,G2.Sf(1)), G2.Sf(end)), 'linear','extrap'), 0), C.m);

D  = readtable(fullfile(C.outTab,'decision_map.csv'));
t  = D.t;  g = D.gamma;
HdSets = {2:8, 2:0.5:8};   % 1 bit 与 0.5 bit 两种离散粒度

gate = (t >= C.snrHard) & (hach(t) >= C.hMin0) & (hach(g) >= C.hMin0);   % 物理与地板门控

% 连续
hc = min(C.m, hach(g));
net_c = C.rFEC * hc .* (gate & (hc <= hach(t) + 1e-9));
% 离散（两种粒度）
hd1 = pickG(g, HdSets{1}, hach);  net_d1 = C.rFEC * hd1 .* (gate & (hd1 <= hach(t) + 1e-9));
hd2 = pickG(g, HdSets{2}, hach);  net_d2 = C.rFEC * hd2 .* (gate & (hd2 <= hach(t) + 1e-9));
% Genie（用真实 t 选熵/选档）
hgc = min(C.m, hach(t));
net_Gc = C.rFEC * hgc .* gate;
hgd1 = pickG(t, HdSets{1}, hach); net_Gd1 = C.rFEC * hgd1 .* gate;
hgd2 = pickG(t, HdSets{2}, hach); net_Gd2 = C.rFEC * hgd2 .* gate;

lv = {'weak','moderate','strong','very_strong'};
rows = {};
for L = 1:4
  idx = D.level == L;
  rows(end+1,:) = {lv{L}, mean(net_c(idx)), mean(net_d1(idx)), mean(net_d2(idx)), ...
                   mean(net_Gc(idx)), mean(net_Gd1(idx)), mean(net_Gd2(idx)), ...
                   100*(mean(net_d1(idx))/max(mean(net_c(idx)),eps) - 1), ...
                   100*(mean(net_d2(idx))/max(mean(net_c(idx)),eps) - 1)};
end
rows(end+1,:) = {'overall', mean(net_c), mean(net_d1), mean(net_d2), ...
                 mean(net_Gc), mean(net_Gd1), mean(net_Gd2), ...
                 100*(mean(net_d1)/mean(net_c) - 1), 100*(mean(net_d2)/mean(net_c) - 1)};
T = cell2table(rows, 'VariableNames', {'level','continuous','disc1bit','disc0p5bit', ...
                 'genie_cont','genie_d1','genie_d05','loss_1bit_pct','loss_0p5bit_pct'});
writetable(T, fullfile(C.outTab,'V3_G06_discrete_mcs.csv'));
fprintf('\n=== 连续选熵 vs 离散选档（bit/复符号，100%% 对应 = 无损失）===\n');
disp(T);
fprintf('校验：连续口径总体应与表 3 的 GRU+退避 1.712 一致 -> %.3f\n', mean(net_c));
fprintf('Genie 连续口径应为 2.195 -> %.3f\n', mean(net_Gc));
end
function h = pickG(g, Hd, hach)
  h = zeros(size(g));
  for i = 1:numel(g)
    a = hach(g(i)); c = Hd(Hd <= a + 1e-9);
    if ~isempty(c), h(i) = max(c); end
  end
end
