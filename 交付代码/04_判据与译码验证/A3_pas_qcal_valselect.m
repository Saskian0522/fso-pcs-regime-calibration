function A3_pas_qcal_valselect()
% A3_PAS_QCAL_VALSELECT  Scheme B：
%   q 与固定基线 H 全部只在验证集上选，测试集只评估一次。
%
%   与 A3_pas_qcal.m 的区别：
%     - q_PCS / q_MCS 由验证集 864 帧的“真实译码成功率对齐”选出；
%     - 选定后固定，测试集 540 帧只跑一次；
%     - 不再用测试集调 q，也不再从测试集拆“留出半集”。
%
%   输出（写入 C.outTabV4）：
%     V3_PAS_valselect_cal.csv      验证集 q 扫描（每臂每 q 的成功率/吞吐）
%     V3_PAS_valselect_test.csv     测试集最终结果（每臂一次）
%     V3_PAS_valselect_log.csv      测试集逐帧记录（arm,q,frame,Rinfo,ok）
%     V3_PAS_valselect_fixed.csv    固定基线 H=5.5 / H=6.0（代理口径）
%
%   运行前：MATLAB 路径需包含 03_熵表与主闭环、04_判据与译码验证、09_口径统一。
%   运行：cd 到 04_判据与译码验证，执行 A3_pas_qcal_valselect。
%
%   2026-12-08

here = fileparts(mfilename('fullpath'));
addpath(fullfile(here, '..', '03_熵表与主闭环'));
addpath(fullfile(here, '..', '09_口径统一'));
addpath(here);

C   = v3_config();
TV4 = v4_pas_table(C.rFEC);
S4  = load(fullfile(C.dataDir, 'v3_sigma_step4.mat'));
r   = 5/6;
Rcap = 5.167;
sh  = 5;   % 论文 20 dB 标称口径

muV = S4.muVa + sh;  trV = S4.trueVa + sh;  lidV = S4.lidVa;
mu  = S4.muTe + sh;  tr  = S4.trueTe + sh;  lid  = S4.lidTe;
imp = S4.impTe;

muV = muV(:); trV = trV(:); lidV = lidV(:);
mu  = mu(:);  tr  = tr(:);  lid  = lid(:);  imp = imp(:);

% 验证集残差（正 = 预测偏乐观）
sV = muV - trV;

% q 候选网格：覆盖主实验的 0.77/0.69 与 0.90/0.82，并留出邻近点
qP = [0.75 0.77 0.80 0.85 0.90];
qM = [0.65 0.69 0.72 0.75 0.80 0.82];

rng(20261208);   % 固定随机种子，保证本次 Scheme B 可复现

% ================= 1) 验证集上扫描 q（真实译码） =================
CAL = table();
for a = {'pcs','mcs_capped'}
    arm = a{1};
    qs = qP; if strcmp(arm,'mcs_capped'), qs = qM; end
    for q = qs
        mLv = zeros(1,4);
        for L = 1:4, mLv(L) = quantile(sV(lidV==L), q); end
        n = numel(muV); nOK = 0; sumD = 0;
        for t = 1:n
            g = muV(t) - mLv(lidV(t));
            if strcmp(arm,'pcs')
                [M,H,~,okp] = pick_act(g, TV4, r);
                if ~okp, continue; end
                [ok, Rr] = pas_dvbs2(M, H, trV(t), r);
                if isnan(Rr), continue; end
                Rg = Rr;
            else
                [M,mm,Rc] = pick_mcs(g, TV4);
                if M == 0, continue; end
                rs = [1/2 2/3 3/4 4/5 5/6];
                valid = (rs*mm) <= Rc + 1e-9 & (rs*mm) <= Rcap + 1e-9;
                if ~any(valid), continue; end
                rr = max(rs(valid));
                ok = uniform_frame(M, rr, trV(t), 10);
                Rg = rr*mm;
            end
            if ok, nOK = nOK + 1; sumD = sumD + Rg; end
        end
        CAL = [CAL; table({arm}, q, n, nOK, 100*nOK/n, sumD/n, ...
              'VariableNames', {'arm','q','nTotal','nOK','succPct','goodput'})]; %#ok<AGROW>
        fprintf('[验证] %-11s q=%.2f 成功 %5.1f%% 吞吐 %.4f\n', ...
                arm, q, 100*nOK/n, sumD/n);
    end
end
writetable(CAL, fullfile(C.outTabV4, 'V3_PAS_valselect_cal.csv'));

% ================= 2) 验证集上选 q 对 =================
pcs = CAL(strcmp(CAL.arm,'pcs'),:);
mcs = CAL(strcmp(CAL.arm,'mcs_capped'),:);
best = inf; qpBest = NaN; qmBest = NaN;
for i = 1:height(pcs)
    for j = 1:height(mcs)
        dSucc = abs(pcs.succPct(i) - mcs.succPct(j));
        dRate = abs(pcs.goodput(i) - mcs.goodput(j)*1.2);  % 次准则：吞吐接近
        key = dSucc + 0.001*dRate;
        if key < best
            best = key; qpBest = pcs.q(i); qmBest = mcs.q(j);
        end
    end
end
fprintf('\n>>> 验证集选定：q_PCS=%.2f  q_MCS=%.2f（验证成功率 %.1f%% / %.1f%%）\n', ...
        qpBest, qmBest, pcs.succPct(pcs.q==qpBest), mcs.succPct(mcs.q==qmBest));

% ================= 3) 测试集只评估一次 =================
% 与 A3_pas_qcal.m 相同的 540 帧抽样（每档 135 帧）
nF = 540; rng(20261128);
per = floor(nF/4); idx = [];
for L = 1:4
    ii = find(lid==L);
    idx = [idx; ii(round(linspace(1,numel(ii),per))')]; %#ok<AGROW>
end
n = numel(idx);

HO = table(); LOGrows = cell(0,5);
for a = {'pcs','mcs_capped'}
    arm = a{1};
    if strcmp(arm,'pcs'), q = qpBest; else, q = qmBest; end
    mLv = zeros(1,4);
    for L = 1:4, mLv(L) = quantile(sV(lidV==L), q); end
    nOK = 0; sumD = 0;
    for t = idx(:)'
        g = mu(t) - mLv(lid(t));
        if strcmp(arm,'pcs')
            [M,H,~,okp] = pick_act(g, TV4, r);
            if ~okp, continue; end
            [ok, Rr] = pas_dvbs2(M, H, tr(t), r);
            if isnan(Rr), continue; end
            Rg = Rr;
        else
            [M,mm,Rc] = pick_mcs(g, TV4);
            if M == 0, continue; end
            rs = [1/2 2/3 3/4 4/5 5/6];
            valid = (rs*mm) <= Rc + 1e-9 & (rs*mm) <= Rcap + 1e-9;
            if ~any(valid), continue; end
            rr = max(rs(valid));
            ok = uniform_frame(M, rr, tr(t), 10);
            Rg = rr*mm;
        end
        LOGrows(end+1,:) = {arm, q, t, Rg, ok}; %#ok<AGROW>
        if ok, nOK = nOK + 1; sumD = sumD + Rg; end
    end
    HO = [HO; table({arm}, q, n, nOK, 100*nOK/n, sumD/n, ...
          'VariableNames', {'arm','q','nTotal','nOK','succPct','goodput'})]; %#ok<AGROW>
    fprintf('[测试] %-11s q=%.2f 成功 %5.1f%% 吞吐 %.4f\n', ...
            arm, q, 100*nOK/n, sumD/n);
end
writetable(HO, fullfile(C.outTabV4, 'V3_PAS_valselect_test.csv'));
L = cell2table(LOGrows, 'VariableNames', {'arm','q','frame','Rinfo','ok'});
writetable(L, fullfile(C.outTabV4, 'V3_PAS_valselect_log.csv'));

% ================= 4) 测试集配对统计（两臂均可评估的帧） =================
lp = L(strcmp(L.arm,'pcs'),:);
lm = L(strcmp(L.arm,'mcs_capped'),:);
[common, ip, im] = intersect(lp.frame, lm.frame);
if ~isempty(common)
    okP = lp.ok(ip); okM = lm.ok(im);
    gP = lp.Rinfo(ip).*okP; gM = lm.Rinfo(im).*okM;
    fprintf('>>> 配对 %d 帧：成功差 %+.2f pp；吞吐 PCS %.4f / MCS %.4f（%+.2f%%）\n', ...
            numel(common), 100*mean(okP)-100*mean(okM), mean(gP), mean(gM), 100*(mean(gP)/mean(gM)-1));

    % 以测试实现为聚类单位的配对 bootstrap（简单版）
    uImp = unique(imp(common)); B = 2000; gain = nan(B,1);
    for b = 1:B
        pickImp = uImp(randi(numel(uImp), numel(uImp), 1));
        sel = [];
        for k = 1:numel(pickImp)
            sel = [sel; find(imp(common)==pickImp(k))]; %#ok<AGROW>
        end
        if isempty(sel), continue; end
        gPb = mean(gP(sel)); gMb = mean(gM(sel));
        if gMb > 0, gain(b) = 100*(gPb/gMb-1); end
    end
    gain = gain(~isnan(gain));
    fprintf('>>> 聚类 bootstrap 95%% CI: [%+.2f%%, %+.2f%%]（%d 次）\n', ...
            prctile(gain,2.5), prctile(gain,97.5), numel(gain));
end

% ================= 5) 固定基线 H=5.5 / H=6.0（代理口径） =================
FIX = table();
for H = [5.5 6.0]
    j = find(abs(TV4.M-256)<1e-9 & abs(TV4.H-H)<1e-9, 1);
    if isempty(j), continue; end
    Rfix = H - (1-r)*8;
    mi = interp1(TV4.Sg, TV4.MI(j,:), tr, 'linear', 'extrap');
    ok = mi >= Rfix - 1e-9;
    FIX = [FIX; table(H, Rfix, 100*mean(ok), Rfix*mean(ok), ...
          'VariableNames', {'H','R','successPct','goodput'})]; %#ok<AGROW>
    fprintf('[固定] H=%.1f R=%.3f：成功率 %5.1f%%，代理吞吐 %.4f\n', ...
            H, Rfix, 100*mean(ok), Rfix*mean(ok));
end
writetable(FIX, fullfile(C.outTabV4, 'V3_PAS_valselect_fixed.csv'));

fprintf('\n完成。结果写入：%s\n', C.outTabV4);
end

% ================= 子函数（与 A3_pas_equirisk.m 一致） =================
function [M,H,R,ok] = pick_act(g, TV4, r)
M=0; H=0; R=0; ok=false;
for step = 0:12
    gg = g - 0.5*step;
    [Mv, Hv, Rv, okv] = v4_pick(gg, TV4);
    if ~okv, continue; end
    mm = log2(Mv);
    if Hv <= r*mm + 1e-6 && Hv >= mm*(r-1) + 2 - 1e-6
        M=Mv; H=Hv; R=Rv; ok=true; return;
    end
end
end

function [M, m, R] = pick_mcs(g, TV4)
M=0; m=0; R=0;
Ms=[4 16 64 256]; Rs=[1/2 2/3 3/4 4/5 5/6];
for a=1:numel(Ms)
    mm=log2(Ms(a));
    iu=find(abs(TV4.M-Ms(a))<1e-9 & abs(TV4.H-mm)<1e-9,1);
    if isempty(iu), continue; end
    mi=interp1(TV4.Sg,TV4.MI(iu,:),min(max(g,TV4.Sg(1)),TV4.Sg(end)),'linear','extrap');
    for b=1:numel(Rs)
        Rc=Rs(b)*mm;
        if mi+1e-9>=Rc && Rc>R, R=Rc; M=Ms(a); m=mm; end
    end
end
end
