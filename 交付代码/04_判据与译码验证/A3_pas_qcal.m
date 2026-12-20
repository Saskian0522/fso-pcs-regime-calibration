function A3_pas_qcal(maxIter)
% A3_PAS_QCAL  真实 PAS 译码的等可靠性对照（分档残差退避 + 每臂一个分位数 q）
%
%   与 A3_pas_equirisk 的区别：
%     原版   g = mu(i) - C.margin - k*sg(i)         （k 式经验退避）
%     本版   g = mu(i) - m_q(lid(i))                （分档残差退避，q 逐臂给定）
%
%   两臂各用一个 q（q_pcs / q_mcs），通过扫描 q_mcs 使两臂译码成功率接近，
%   从而在“同一方法族”下实现等可靠性对照。
%
%   用法：A3_pas_qcal()         % 默认 maxIter = 10
%         A3_pas_qcal(10)
%
%   输出（写入 C.outTabV4）：
%     V3_PAS_qcal_sweep.csv   每个 (arm,q) 的总成功率与吞吐
%     V3_PAS_qcal_log.csv     逐帧记录（arm,q,frame,Rinfo,ok），用于配对分析
%
%   2026-12-04

if nargin < 1 || isempty(maxIter), maxIter = 10; end

C   = v3_config();
TV4 = v4_pas_table(C.rFEC);
S4  = load(fullfile(C.dataDir,'v3_sigma_step4.mat'));
r   = 5/6;
Rcap = 5.167;

% ---------- 数据（与 A3_pas_equirisk 完全一致） ----------
sh = 5;   % 论文 20 dB 标称口径（+5 dB；C.snrShiftDB=15 不适用于本口径）
ev = getenv('PAPER_SHIFT'); if ~isempty(ev), sh = str2double(ev); end
fprintf('[A3_pas_qcal] SNR shift = %+g dB\n', sh);
mu = S4.muTe + sh;  tr = S4.trueTe + sh;  sg = S4.sigTe;  lid = S4.lidTe;
muV = S4.muVa + sh; trV = S4.trueVa + sh;  lidV = S4.lidVa;

% ---------- 验证集残差 → 分档分位数 ----------
sV = muV(:) - trV(:);          % 验证集残差（正 = 预测偏乐观）
lidV = lidV(:);
qList = [0.40 0.50 0.60 0.70 0.75 0.80 0.85 0.90 0.95 0.98];
mQ = zeros(numel(qList), 4);   % mQ(j, level)
for j = 1:numel(qList)
  for L = 1:4
    mQ(j,L) = quantile(sV(lidV==L), qList(j));
  end
end
fprintf('分档分位数裕量 (dB)：\n');
fprintf('  q     '); fprintf('%8.2f', qList); fprintf('\n');
for L = 1:4
  fprintf('  档%d   ', L); fprintf('%8.3f', mQ(:,L)); fprintf('\n');
end

% ---------- 540 帧抽样（与原版同一种子、同一位置） ----------
nF = 540;
rng(20261128);
per = floor(nF/4); idx = [];
for L = 1:4
  ii = find(lid==L);
  idx = [idx; ii(round(linspace(1,numel(ii),per))')]; %#ok<AGROW>
end
n = numel(idx);
fprintf('\n共 %d 帧（每档 %d）\n', n, per);

% ---------- 两臂的分位数安排 ----------
% PCS 臂固定 q = 0.90；MCS 臂扫描，找成功率最接近的一组
QPCS  = 0.90;
QMCS_LIST = [0.82 0.86];

ARMS = [ repmat({'pcs'}, numel([QPCS]), 1); ...
         repmat({'mcs_capped'}, numel(QMCS_LIST), 1) ];
QS   = [ QPCS, QMCS_LIST ];

OUT = table(); LOGrows = cell(0,5);

for a = 1:numel(ARMS)
  arm = ARMS{a}; q = QS(a);
  j = find(abs(qList-q) < 1e-9, 1);
  if isempty(j)
    % q 不在预设网格上时现场计算
    mLv = zeros(1,4);
    for L = 1:4, mLv(L) = quantile(sV(lidV==L), q); end
  else
    mLv = mQ(j,:);
  end

  nOK = 0; sumD = 0;
  for t = 1:n
    i = idx(t);
    g = mu(i) - mLv(lid(i));          % <<< 分档残差退避
    if strcmp(arm,'pcs')
      [M,H,~,okp] = pick_act(g, TV4, r);
      if ~okp, continue; end
      [ok, Rr] = pas_dvbs2(M, H, tr(i), r);
      if isnan(Rr), continue; end
      Rg = Rr;
    else
      [M, mm, Rc] = pick_mcs(g, TV4);
      if M == 0, continue; end
      rs = [1/2 2/3 3/4 4/5 5/6];
      valid = (rs*mm) <= Rc + 1e-9;
      valid = valid & (rs*mm <= Rcap + 1e-9);
      if ~any(valid), continue; end
      rr = max(rs(valid));
      ok = uniform_frame(M, rr, tr(i), maxIter);
      Rg = rr*mm;
    end
    LOGrows(end+1,:) = {arm, q, i, Rg, ok}; %#ok<AGROW>
    if ok, nOK = nOK + 1; sumD = sumD + Rg; end
  end

  OUT = [OUT; table({arm}, q, n, nOK, 100*nOK/n, sumD/n, ...
        'VariableNames',{'arm','q','nTotal','nOK','succPct','goodput'})]; %#ok<AGROW>
  fprintf('%-11s q=%.2f 成功%5.1f%% 吞吐%.4f\n', arm, q, 100*nOK/n, sumD/n);
end

disp(OUT);
writetable(OUT, fullfile(C.outTabV4,'V3_PAS_qcal_sweep.csv'));
L = cell2table(LOGrows, 'VariableNames', {'arm','q','frame','Rinfo','ok'});
writetable(L, fullfile(C.outTabV4,'V3_PAS_qcal_log.csv'));

% ---------- 自动挑出成功率最接近 PCS 的 MCS 配置 ----------
pcsRow = OUT(strcmp(OUT.arm,'pcs'),:);
mcsRows = OUT(strcmp(OUT.arm,'mcs_capped'),:);
[~,kbest] = min(abs(mcsRows.succPct - pcsRow.succPct));
fprintf('\n>>> 最佳等可靠性配对：PCS q=%.2f (%.1f%%, %.4f)  vs  MCS q=%.2f (%.1f%%, %.4f)\n', ...
  pcsRow.q(1), pcsRow.succPct(1), pcsRow.goodput(1), ...
  mcsRows.q(kbest), mcsRows.succPct(kbest), mcsRows.goodput(kbest));
fprintf('>>> 吞吐增益 = %.2f%%\n', 100*(pcsRow.goodput(1)/mcsRows.goodput(kbest)-1));
end
