function A3_pas_qcal_holdout()
% A3_PAS_QCAL_HOLDOUT  分档残差退避下的留出子集检验（全文无 k）
%
%   1) 把 20 个独立测试实现按编号奇偶分为校准半集 / 留出半集（各 10 个、每档 5 个）
%   2) 仅在校准半集上扫描 q，选出使两臂译码成功率最接近的 (q_pcs, q_mcs)
%   3) 用固定的 q 在留出半集上评估，给出吞吐增益与逐帧记录
%
%   输出：
%     V3_PAS_qcal_holdout_cal.csv   校准半集的 q 扫描结果
%     V3_PAS_qcal_holdout.csv       留出半集的最终对照
%     V3_PAS_qcal_holdout_log.csv   留出半集逐帧记录（用于聚类 bootstrap）

C   = v3_config();
TV4 = v4_pas_table(C.rFEC);
S4  = load(fullfile(C.dataDir,'v3_sigma_step4.mat'));
r   = 5/6;  Rcap = 5.167;
sh  = 5;

mu = S4.muTe + sh;  tr = S4.trueTe + sh;  lid = S4.lidTe;  imp = S4.impTe;
mu = mu(:); tr = tr(:); lid = lid(:); imp = imp(:);
muV = S4.muVa + sh; trV = S4.trueVa + sh; lidV = S4.lidVa;
sV = muV(:) - trV(:);  lidV = lidV(:);

% ---------- 按实现编号奇偶划分 ----------
uImp = unique(imp);
calImp = uImp(mod(uImp,2)==1);
hoImp  = uImp(mod(uImp,2)==0);
idxCal = find(ismember(imp, calImp));
idxHO  = find(ismember(imp, hoImp));
fprintf('校准半集：%d 个实现，%d 帧 | 留出半集：%d 个实现，%d 帧\n', ...
        numel(calImp), numel(idxCal), numel(hoImp), numel(idxHO));

qcP = [0.75 0.77];
qcM = [0.65 0.69 0.72 0.75];

CAL = table();
for arm = {'pcs','mcs_capped'}
  a = arm{1};
  qs = qcP; if strcmp(a,'mcs_capped'), qs = qcM; end
  for q = qs
    mLv = zeros(1,4);
    for L=1:4, mLv(L) = quantile(sV(lidV==L), max(q,1e-3)); end
    nOK = 0; sumD = 0;
    for t = idxCal(:)'
      g = mu(t) - mLv(lid(t));
      if strcmp(a,'pcs')
        [M,H,~,okp] = pick_act(g, TV4, r);
        if ~okp, continue; end
        [ok, Rr] = pas_dvbs2(M, H, tr(t), r);
        if isnan(Rr), continue; end
        Rg = Rr;
      else
        [M, mm, Rc] = pick_mcs(g, TV4);
        if M == 0, continue; end
        rs = [1/2 2/3 3/4 4/5 5/6];
        valid = (rs*mm) <= Rc + 1e-9 & (rs*mm) <= Rcap + 1e-9;
        if ~any(valid), continue; end
        rr = max(rs(valid));
        ok = uniform_frame(M, rr, tr(t), 10);
        Rg = rr*mm;
      end
      if ok, nOK = nOK + 1; sumD = sumD + Rg; end
    end
    CAL = [CAL; table({a}, q, numel(idxCal), nOK, 100*nOK/numel(idxCal), sumD/numel(idxCal), ...
          'VariableNames',{'arm','q','nTotal','nOK','succPct','goodput'})]; %#ok<AGROW>
    fprintf('[校准] %-11s q=%.2f 成功 %5.1f%% 吞吐 %.4f\n', a, q, 100*nOK/numel(idxCal), sumD/numel(idxCal));
  end
end
writetable(CAL, fullfile(C.outTabV4,'V3_PAS_qcal_holdout_cal.csv'));

% ---------- 在校准半集上选匹配对 ----------
pcs = CAL(strcmp(CAL.arm,'pcs'),:);
mcs = CAL(strcmp(CAL.arm,'mcs_capped'),:);
best = inf; qpBest = NaN; qmBest = NaN;
for i = 1:height(pcs)
  for j = 1:height(mcs)
    dSucc = abs(pcs.succPct(i) - mcs.succPct(j));
    dRate = abs(pcs.goodput(i) - mcs.goodput(j)*1.2);   % 次准则：吞吐接近
    key = dSucc + 0.001*dRate;
    if key < best
      best = key; qpBest = pcs.q(i); qmBest = mcs.q(j);
    end
  end
end
fprintf('\n>>> 校准半集选定：q_pcs=%.2f  q_mcs=%.2f\n', qpBest, qmBest);

% ---------- 留出半集评估 ----------
HO = table(); LOGrows = cell(0,5);
for arm = {'pcs','mcs_capped'}
  a = arm{1};
  if strcmp(a,'pcs'), q = qpBest; else, q = qmBest; end
  mLv = zeros(1,4);
  for L=1:4, mLv(L) = quantile(sV(lidV==L), max(q,1e-3)); end
  nOK = 0; sumD = 0;
  for t = idxHO(:)'
    g = mu(t) - mLv(lid(t));
    if strcmp(a,'pcs')
      [M,H,~,okp] = pick_act(g, TV4, r);
      if ~okp, continue; end
      [ok, Rr] = pas_dvbs2(M, H, tr(t), r);
      if isnan(Rr), continue; end
      Rg = Rr;
    else
      [M, mm, Rc] = pick_mcs(g, TV4);
      if M == 0, continue; end
      rs = [1/2 2/3 3/4 4/5 5/6];
      valid = (rs*mm) <= Rc + 1e-9 & (rs*mm) <= Rcap + 1e-9;
      if ~any(valid), continue; end
      rr = max(rs(valid));
      ok = uniform_frame(M, rr, tr(t), 10);
      Rg = rr*mm;
    end
    LOGrows(end+1,:) = {a, q, t, Rg, ok}; %#ok<AGROW>
    if ok, nOK = nOK + 1; sumD = sumD + Rg; end
  end
  HO = [HO; table({a}, q, numel(idxHO), nOK, 100*nOK/numel(idxHO), sumD/numel(idxHO), ...
        'VariableNames',{'arm','q','nTotal','nOK','succPct','goodput'})]; %#ok<AGROW>
  fprintf('[留出] %-11s q=%.2f 成功 %5.1f%% 吞吐 %.4f\n', a, q, 100*nOK/numel(idxHO), sumD/numel(idxHO));
end

disp(HO);
gP = HO.goodput(strcmp(HO.arm,'pcs'));
gM = HO.goodput(strcmp(HO.arm,'mcs_capped'));
fprintf('>>> 留出子集吞吐增益 = %+.2f%%\n', 100*(gP/gM-1));

writetable(HO, fullfile(C.outTabV4,'V3_PAS_qcal_holdout.csv'));
L = cell2table(LOGrows, 'VariableNames', {'arm','q','frame','Rinfo','ok'});
writetable(L, fullfile(C.outTabV4,'V3_PAS_qcal_holdout_log.csv'));
end
