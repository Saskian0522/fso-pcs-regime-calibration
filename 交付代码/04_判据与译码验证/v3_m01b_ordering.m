function v3_m01b_ordering()
% 补充：判据偏差 δ 下，各策略有效吞吐与“退避 vs 点预测”差距是否保持
C  = v3_config();
G  = load(fullfile(C.dataDir,'v3_f02_gmi.mat'));
S4 = load(fullfile(C.dataDir,'v3_sigma_step4.mat'));
Sg = G.Sg_coarse(:)';
m = C.m; rFEC = C.rFEC; hMin0 = C.hMin0;
hach = @(x) min(max(interp1(G.Sf, G.hf, min(max(x,G.Sf(1)),G.Sf(end)),'linear','extrap'),0), m);

t = S4.trueTe(:); mu = S4.muTe(:); sg = S4.sigTe(:);
gBO = mu - C.margin - C.kDefault*sg;

dlt = -1.5:0.25:1.5;
rows = {};
for i = 1:numel(dlt)
  d = dlt(i);
  % 点预测（k=0）
  H0 = min(m, hach(mu));
  ok0 = (t >= C.snrHard) & (hach(t+d) >= hMin0) & (hach(mu) >= hMin0) & (H0 <= hach(t+d));
  T0 = mean(rFEC*H0.*ok0);
  % 退避（k=3）
  H3 = min(m, hach(gBO));
  ok3 = (t >= C.snrHard) & (hach(t+d) >= hMin0) & (hach(gBO) >= hMin0) & (H3 <= hach(t+d));
  T3 = mean(rFEC*H3.*ok3);
  rows(end+1,:) = {d, T0, T3, T3-T0};
end
T = cell2table(rows, 'VariableNames', {'delta_dB','GRU_point','GRU_backoff','gap'});
writetable(T, fullfile(C.outTab,'V3_M01_ordering.csv'));
fprintf('=== 判据偏差 δ 下：点预测 vs 退避 ===\n'); disp(T);
fprintf('差距符号在 δ∈[%.2f, %.2f] 内%s\n', min(dlt), max(dlt), ...
        iif(all(T.gap > 0) | all(T.gap < 0), "保持不变（退避始终更优）" , "会翻转"));
end
function s = iif(c,a,b)
  if c, s = a; else, s = b; end
end
