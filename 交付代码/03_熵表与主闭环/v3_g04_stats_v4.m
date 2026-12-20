function v3_g04_stats_v4()
% V3_G04_STATS  【P0-1 / P0-2】按实现聚合 + bootstrap 置信区间 + 按档最优 k
%
%  数据：v3_f05_final.mat 的 net(1080x5) 逐帧净速率、lidTe/impTe(实现编号)
%  输出：tables/V3_G04_ci_by_level.csv, _ci_overall.csv, _paired.csv, _kstar.csv
%
%  说明：测试集每档 5 个独立实现（共 20 个），帧间强相关，故统一采用
%        “按实现重采样”的 cluster bootstrap（B=4000），而不是按帧重采样。

C = v3_config();
S = load(fullfile(C.dataDir,'v3_f05_final_v4.mat'));   % V4 闭环结果
S4 = load(fullfile(C.dataDir,'v3_sigma_step4.mat'));

net = S.net;  methods = S.methods;
lid = S4.lidTe(:); imp = S4.impTe(:);
lvName = {'weak','moderate','strong','very_strong'};
B = 4000; rng(20261105);

% ---- 逐实现统计 ----
key = lid * 1000 + imp;
[uk, ~, gi] = unique(key);
nR = numel(uk);
Mn = zeros(nR, size(net,2));   % 该实现的平均净吞吐
Fr = zeros(nR, size(net,2));   % 该实现的失败率(%)
wr = zeros(nR, size(net,2));   % 该实现的报废率(%)（用 net==0 且 hpick>hach 无法区分，这里用失败率代理）
for r = 1:nR
  m = (gi == r);
  Mn(r,:) = mean(net(m,:), 1);
  Fr(r,:) = 100 * mean(net(m,:) == 0, 1);
end
impLid = arrayfun(@(k) lid(find(key==k,1)), uk);

% ---- 分档：均值、样本标准差、t 区间、bootstrap 区间 ----
rows = {};
for L = 1:4
  idx = find(impLid == L);
  for j = 1:numel(methods)
    x = Mn(idx, j);
    mu = mean(x);  sd = std(x);
    n = numel(x);
    tc = tinv(0.975, n-1);
    tlo = mu - tc*sd/sqrt(n);  thi = mu + tc*sd/sqrt(n);
    % cluster bootstrap
    bs = zeros(B,1);
    for b = 1:B
      s = x(randi(n, n, 1));
      bs(b) = mean(s);
    end
    rows(end+1,:) = {lvName{L}, methods{j}, mu, sd, tlo, thi, prctile(bs,2.5), prctile(bs,97.5)};
  end
end
Tc = cell2table(rows, 'VariableNames', {'level','method','mean','sd','ci_lo_t','ci_hi_t','ci_lo_bs','ci_hi_bs'});
writetable(Tc, fullfile(C.outTabV4,'V3_G04_ci_by_level.csv'));
fprintf('\n=== 分档净吞吐（均值 ± 95%% CI，按实现 bootstrap）===\n');
for L = 1:4
  fprintf('%-11s', lvName{L});
  for j = 1:numel(methods)
    r = Tc(strcmp(Tc.level,lvName{L}) & strcmp(Tc.method,methods{j}), :);
    fprintf(' | %s %.3f [%.3f,%.3f]', methods{j}, r.mean, r.ci_lo_bs, r.ci_hi_bs);
  end
  fprintf('\n');
end

% ---- 总体（20 个实现）----
rows = {};
for j = 1:numel(methods)
  x = Mn(:, j); mu = mean(x); sd = std(x); n = numel(x);
  bs = zeros(B,1);
  for b = 1:B, s = x(randi(n,n,1)); bs(b) = mean(s); end
  rows(end+1,:) = {methods{j}, mu, sd, prctile(bs,2.5), prctile(bs,97.5)};
end
To = cell2table(rows, 'VariableNames', {'method','mean','sd','ci_lo_bs','ci_hi_bs'});
writetable(To, fullfile(C.outTabV4,'V3_G04_ci_overall.csv'));
fprintf('\n=== 总体（20 个实现）===\n');
disp(To);

% ---- 配对差：GRU-BO 相对其他策略（按实现配对，显著性用符号检验+bootstrap）----
pairs = {[4 3],'GRU-BO vs GRU'; [4 2],'GRU-BO vs Persistence'; [4 1],'GRU-BO vs Fixed'};
rows = {};
for L = 0:4
  if L == 0, idx = 1:nR; nm = 'overall'; else, idx = find(impLid==L); nm = lvName{L}; end
  for q = 1:size(pairs,1)
    a = pairs{q,1}(1); b = pairs{q,1}(2);
    d = Mn(idx,a) - Mn(idx,b);
    mu = mean(d); n = numel(d);
    bs = zeros(B,1);
    for bb = 1:B, s = d(randi(n,n,1)); bs(bb) = mean(s); end
    npos = sum(d > 0);
    pSign = 2*min(binocdf(npos,n,0.5), 1-binocdf(npos-1,n,0.5));
    rows(end+1,:) = {nm, pairs{q,2}, mu, prctile(bs,2.5), prctile(bs,97.5), npos, n, pSign};
  end
end
Tp = cell2table(rows, 'VariableNames', {'level','pair','delta','ci_lo','ci_hi','n_pos','n','p_sign'});
writetable(Tp, fullfile(C.outTabV4,'V3_G04_paired.csv'));
fprintf('\n=== 配对差（正值 = 前者更好）===\n');
disp(Tp(1:min(12,height(Tp)), :));

% ---- 按档最优 k ----
rows = {};
for L = 1:4
  [v, i] = max(S.tpK(L,:));
  j3 = find(abs(S.kL - 3) < 1e-9, 1);
  rows(end+1,:) = {lvName{L}, S.kL(i), v, S.tpK(L,j3), 100*(S.tpK(L,j3)/v - 1), ...
                   S.vlK(L,i), S.vlK(L,j3)};
end
Tk = cell2table(rows, 'VariableNames', {'level','k_opt','net_at_kopt','net_at_k3','loss_k3_pct', ...
                                        'waste_at_kopt','waste_at_k3'});
writetable(Tk, fullfile(C.outTabV4,'V3_G04_kstar.csv'));
fprintf('\n=== 按档最优 k ===\n');
disp(Tk);
fprintf('每帧净速率为 0 即计失败；20 个测试实现，cluster bootstrap B=%d\n', B);
end
