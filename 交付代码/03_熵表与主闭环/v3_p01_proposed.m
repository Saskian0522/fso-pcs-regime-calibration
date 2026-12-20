function v3_p01_proposed()
% V3_P01_PROPOSED  为“结果图补充”生成数据：
%   ① Genie 差距的损失分解（waste / withheld / conservative）
%   ② 预测质量敏感性（给 μ 加噪，看退避吞吐如何退化）
%   ③ 所选熵的分布（连续 vs 离散）
%   ④ 效率—可靠性散点（直接由已有表导出）
C  = v3_config();
G2 = load(fullfile(C.dataDir,'v3_f02_gmi.mat'));
S4 = load(fullfile(C.dataDir,'v3_sigma_step4.mat'));
hach = @(s) min(max(interp1(G2.Sf,G2.hf, min(max(s,G2.Sf(1)),G2.Sf(end)),'linear','extrap'),0), C.m);

t = S4.trueTe(:); mu = S4.muTe(:); sg = S4.sigTe(:); lv = S4.lidTe(:);
lvN = C.levelKeys;

% ======== ① 损失分解（GRU+退避 vs Genie）========
g  = C.rFEC * min(C.m, hach(t)) .* ((t >= C.snrHard) & (hach(t) >= C.hMin0));
gt = mu - C.margin - C.kDefault*sg;
h  = min(C.m, hach(gt));
gate = (t >= C.snrHard) & (hach(t) >= C.hMin0) & (hach(gt) >= C.hMin0);
ok = gate & (h <= hach(t) + 1e-9);
a  = C.rFEC * h .* ok;

cls = zeros(size(t));
for i = 1:numel(t)
  if t(i) < C.snrHard,            cls(i) = 2;   % hard
  elseif hach(t(i)) < C.hMin0,    cls(i) = 3;   % floor
  elseif hach(gt(i)) < C.hMin0,   cls(i) = 4;   % withheld
  elseif h(i) > hach(t(i)),       cls(i) = 5;   % waste
  else,                           cls(i) = 1;   % success
  end
end
rows = {};
for L = 1:4
  m = lv == L;
  rows(end+1,:) = {lvN{L}, mean(g(m)), ...
      sum((g-a).*(cls==5 & m))/sum(m), sum((g-a).*(cls==4 & m))/sum(m), ...
      sum((g-a).*(cls==1 & m))/sum(m), mean(a(m))};
end
rows(end+1,:) = {'overall', mean(g), sum((g-a).*(cls==5))/numel(t), ...
                 sum((g-a).*(cls==4))/numel(t), sum((g-a).*(cls==1))/numel(t), mean(a)};
T1 = cell2table(rows, 'VariableNames', {'level','genie','loss_waste','loss_withheld','loss_lowentropy','achieved'});
writetable(T1, fullfile(C.outTab,'V3_P01_loss_decomp.csv'));
fprintf('① 损失分解（bit/复符号）\n'); disp(T1);

% ======== ② 预测质量敏感性 ========
nz = [0 0.25 0.5 1 1.5 2 3 4];     % 给 μ 叠加的高斯噪声标准差（dB）
rng(20261109);
Nrep = 20;
rows = {};
for s = nz
  tp = zeros(1,4);
  for r = 1:Nrep
    mun = mu + s*randn(size(mu));
    gtn = mun - C.margin - C.kDefault*sg;
    hn = min(C.m, hach(gtn));
    gn = (t >= C.snrHard) & (hach(t) >= C.hMin0) & (hach(gtn) >= C.hMin0);
    okn = gn & (hn <= hach(t) + 1e-9);
    nn = C.rFEC * hn .* okn;
    for L = 1:4, tp(L) = tp(L) + mean(nn(lv==L)); end
  end
  tp = tp / Nrep;
  rows(end+1,:) = {s, tp(1), tp(2), tp(3), tp(4), mean(tp)};
end
T2 = cell2table(rows, 'VariableNames', {'noise_dB','weak','moderate','strong','very_strong','overall'});
writetable(T2, fullfile(C.outTab,'V3_P01_noise_sensitivity.csv'));
fprintf('\n② 预测噪声敏感性\n'); disp(T2);

% ======== ③ 所选熵分布 ========
edges = 0:0.5:C.m;
rows = {};
for L = 1:4
  m = lv == L;
  c = histcounts(h(m), edges);
  rows(end+1,:) = [{lvN{L}}, num2cell(c)];
end
T3 = cell2table(rows, 'VariableNames', [{'level'}, arrayfun(@(e) sprintf('e%0.1f', e), edges(1:end-1), 'UniformOutput', false)]);
writetable(T3, fullfile(C.outTab,'V3_P01_entropy_hist.csv'));
fprintf('\n③ 所选熵分布（行=档，列=区间的帧数）：已导出\n');
fprintf('   edges: %s\n', mat2str(edges, 3));

% ======== ④ 效率—可靠性 ========
S = load(fullfile(C.dataDir,'v3_f05_final.mat'));
rows = {};
for L = 1:4
  for j = 1:5
    rows(end+1,:) = {lvN{L}, S.methods{j}, S.TP_tf(L,j), 100*S.tp(L,j)/S.tp(L,5)};
  end
end
T4 = cell2table(rows, 'VariableNames', {'level','method','failPct','efficiencyPct'});
writetable(T4, fullfile(C.outTab,'V3_P01_pareto.csv'));
fprintf('\n④ 效率—可靠性 已导出\n');
end


