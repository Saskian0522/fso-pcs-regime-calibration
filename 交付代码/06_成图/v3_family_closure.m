function v3_family_closure()
% 同族网络在【同一闭环决策】下的有效吞吐对比
% 目的：证明选 GRU 不是看 RMSE，而是看决策层的后果
C  = v3_config();
G  = load(fullfile(C.dataDir,'v3_f02_gmi.mat'));
S  = load(fullfile(C.dataDir,'step10_preds.mat'));
hach = @(x) min(max(interp1(G.Sf, G.hf, min(max(x,G.Sf(1)),G.Sf(end)),'linear','extrap'),0), C.m);

t   = S.trueDb(:);
nm  = S.names;
mu  = S.predMean;                 % 1080 x 4
sg  = std(S.Pall, 0, 3);          % 1080 x 4（种子间离散度）
pa  = S.params(:); la = S.lat(:);
lv  = S.testLid(:);

rows = {};
for j = 1:numel(nm)
  for mode = 1:2           % 1 = 点预测(m0 only), 2 = 退避(k=3)
    if mode == 1
      gth = mu(:,j) - C.margin;  tag = "point";
    else
      gth = mu(:,j) - C.margin - C.kDefault*sg(:,j); tag = "backoff";
    end
    h    = min(C.m, hach(gth));
    gate = (t >= C.snrHard) & (hach(t) >= C.hMin0) & (hach(gth) >= C.hMin0);
    ok   = gate & (h <= hach(t) + 1e-9);
    gp   = mean(C.rFEC * h .* ok);
    waste = mean(gate & (h > hach(t) + 1e-9));
    fail  = mean(gate & (h > hach(t) + 1e-9)) + mean(~gate);
    rows(end+1,:) = {nm{j}, tag, pa(j), la(j), gp, 100*waste, 100*fail};
  end
end
T = cell2table(rows, 'VariableNames', {'model','mode','params','latency_ms','goodput','wastePct','failPct'});
writetable(T, fullfile(C.outTab,'V3_family_closure.csv'));
fprintf('=== 同族网络闭环对比 ===\n'); disp(T);

% 以 GRU 退避为基准的差额
base = T.goodput(strcmp(T.model,'GRU') & strcmp(T.mode,'backoff'));
fprintf('\n相对 GRU(backoff=%.3f) 的差距：\n', base);
for i = 1:height(T)
  fprintf('  %-8s %-8s  %+.3f  (%+.1f%%)\n', T.model{i}, T.mode{i}, T.goodput(i)-base, 100*(T.goodput(i)-base)/base);
end
end
