function v3_e01_e03()
% E1：分档 bootstrap 置信区间（按实现重采样，B=4000）
% E3：通道统计量（相邻帧 |ΔSNR|、自相关时间 τ_c/T_f）
C  = v3_config();
S  = load(fullfile(C.dataDir,'v3_f05_final.mat'));
S4 = load(fullfile(C.dataDir,'v3_sigma_step4.mat'));

net = S.net;                 % 1080 x 5  逐帧净速率
mp  = S.methods;
lv  = S4.lidTe(:);
imp = S4.impTe(:);
t   = S4.trueTe(:);
lvN = C.levelKeys;

% ---------- E1：分档 CI ----------
B = 4000; rng(20261111);
rows = {};
for L = 1:4
  sel = find(lv == L);
  u   = unique(imp(sel));           % 该档的实现编号
  nU  = numel(u);
  for j = 1:numel(mp)
    mu = zeros(B,1);
    for b = 1:B
      pick = u(randi(nU, nU, 1));
      v = [];
      for q = 1:nU
        v = [v; net(sel(imp(sel)==pick(q)), j)]; %#ok<AGROW>
      end
      mu(b) = mean(v);
    end
    rows(end+1,:) = {lvN{L}, mp{j}, mean(net(sel,j)), prctile(mu,2.5), prctile(mu,97.5), nU};
  end
end
T1 = cell2table(rows, 'VariableNames', {'level','method','mean','lo95','hi95','nImpl'});
writetable(T1, fullfile(C.outTab,'V3_E01_ci_by_level.csv'));
fprintf('=== E1 分档 CI ===\n'); disp(T1);
fprintf('CI 宽度（强档，退避）：%.3f ~ %.3f\n', ...
  T1.lo95(strcmp(T1.level,'strong') & strcmp(T1.method,'GRU-BO')), ...
  T1.hi95(strcmp(T1.level,'strong') & strcmp(T1.method,'GRU-BO')));

% ---------- E3：通道统计量 ----------
Tf = C.frameSec;    % 帧周期（秒）
rows = {};
for L = 1:4
  sel = find(lv == L);
  u   = unique(imp(sel));
  dA = []; acf1 = []; tau = [];
  for q = 1:numel(u)
    idx = sel(imp(sel) == u(q));          % 同一实现内按帧顺序
    x = t(idx);
    if numel(x) < 8, continue; end
    dx = diff(x);
    dA = [dA; abs(dx)];                    %#ok<AGROW>
    xc = x - mean(x);
    r1 = (xc(1:end-1)' * xc(2:end)) / (xc' * xc);
    acf1(end+1) = r1;                      %#ok<AGROW>
    % 1/e 相关时间（线性插值）
    ac = xcorr(xc, 40, 'coeff'); ac = ac(41:end);
    k = find(ac < exp(-1), 1);
    if isempty(k), k = numel(ac); end
    tau(end+1) = k - 1;                    %#ok<AGROW>
  end
  rows(end+1,:) = {lvN{L}, mean(dA), std(dA), mean(acf1), mean(tau), mean(tau)*Tf*1e3, mean(tau)*Tf/ (1/C.frameHz)};
end
T2 = cell2table(rows, 'VariableNames', {'level','meanAbsDelta_dB','stdAbsDelta_dB','acf1', ...
   'tau_frames','tau_ms','tauOverTf'});
writetable(T2, fullfile(C.outTab,'V3_E03_chan_stats.csv'));
fprintf('\n=== E3 通道统计量 ===\n'); disp(T2);
end
