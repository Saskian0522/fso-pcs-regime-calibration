function A3_fixedH_major6()
% Major 6 实验：
%   1) 固定速率 H=2:0.5:8 的代理吞吐扫描（验证集 864 / 测试集 540）；
%   2) H=5.5 与 H=6.0 在验证集和测试集上的真实 DVB-S2 译码对比。
%
% 输出到 C.outTabV4：
%   V3_fixedH_proxy.csv          代理口径扫描（val/test × H）
%   V3_fixedH_decode.csv         真实译码（val/test × H=5.5/6.0）
%   V3_fixedH_decode_regime.csv  真实译码分档
%   V3_fixedH_decode_log.csv     逐帧记录
%
% 2026-06-10

here = fileparts(mfilename('fullpath'));
addpath(fullfile(here, '..', '03_熵表与主闭环'));
addpath(fullfile(here, '..', '09_口径统一'));
addpath(here);

C = v3_config();
TV4 = v4_pas_table(C.rFEC);
S4 = load(fullfile(C.dataDir, 'v3_sigma_step4.mat'));
r = 5/6; sh = 5; Rcap = 5.167;

muV = S4.muVa + sh; trV = S4.trueVa + sh; lidV = S4.lidVa;
mu  = S4.muTe + sh; tr  = S4.trueTe + sh; lid  = S4.lidTe;
muV=muV(:); trV=trV(:); lidV=lidV(:);
mu=mu(:); tr=tr(:); lid=lid(:);

% 与论文一致的 540 帧测试抽样
nF = 540; rng(20261128);
per = floor(nF/4); idx = [];
for L = 1:4
    ii = find(lid==L);
    idx = [idx; ii(round(linspace(1,numel(ii),per))')]; %#ok<AGROW>
end

% ================= 1) 代理扫描 =================
Hlist = 2:0.5:8;
PROXY = table();
for ds = {'validation','test'}
    dname = ds{1};
    if strcmp(dname,'validation')
        tt = trV; ll = lidV;
    else
        tt = tr(idx); ll = lid(idx);
    end
    for H = Hlist
        j = find(abs(TV4.M-256)<1e-9 & abs(TV4.H-H)<1e-9, 1);
        if isempty(j), continue; end
        Rfix = H - (1-r)*8;
        mi = interp1(TV4.Sg, TV4.MI(j,:), tt, 'linear', 'extrap');
        ok = mi >= Rfix - 1e-9;
        PROXY = [PROXY; table({dname}, H, Rfix, numel(tt), sum(ok), ...
                100*mean(ok), Rfix*mean(ok), ...
                'VariableNames', {'dataset','H','R','nTotal','nOK','succPct','goodput'})]; %#ok<AGROW>
        fprintf('[proxy] %-10s H=%.1f R=%.3f succ=%5.1f%% gp=%.4f\n', ...
                dname, H, Rfix, 100*mean(ok), Rfix*mean(ok));
    end
end
writetable(PROXY, fullfile(C.outTabV4, 'V3_fixedH_proxy.csv'));

% ================= 2) 真实译码 =================
DEC = table(); REG = table(); LOGrows = cell(0,5);
for ds = {'validation','test'}
    dname = ds{1};
    if strcmp(dname,'validation')
        tt = trV; ll = lidV; n = numel(trV);
    else
        tt = tr(idx); ll = lid(idx); n = numel(idx);
    end
    for H = [5.5 6.0]
        Rfix = H - (1-r)*8;
        rng(20261210);  % 每个臂固定同一随机种子
        nOK = 0; sumD = 0;
        nOKr = zeros(1,4); sumDr = zeros(1,4); nr = zeros(1,4);
        for t = 1:n
            [ok, Rr, ~] = pas_dvbs2(256, H, tt(t), r);
            ok = ok && ~isnan(Rr);
            if ok
                nOK = nOK + 1; sumD = sumD + Rfix;
                nOKr(ll(t)) = nOKr(ll(t)) + 1; sumDr(ll(t)) = sumDr(ll(t)) + Rfix;
            end
            nr(ll(t)) = nr(ll(t)) + 1;
            LOGrows(end+1,:) = {dname, H, t, Rfix, ok}; %#ok<AGROW>
        end
        DEC = [DEC; table({dname}, H, Rfix, n, nOK, 100*nOK/n, sumD/n, ...
               'VariableNames', {'dataset','H','R','nTotal','nOK','succPct','goodput'})]; %#ok<AGROW>
        fprintf('[decode] %-10s H=%.1f R=%.3f succ=%5.1f%% gp=%.4f\n', ...
                dname, H, Rfix, 100*nOK/n, sumD/n);
        for L = 1:4
            if nr(L)==0, continue; end
            REG = [REG; table({dname}, H, L, nr(L), nOKr(L), 100*nOKr(L)/nr(L), ...
                   sumDr(L)/nr(L), 'VariableNames', ...
                   {'dataset','H','regime','nTotal','nOK','succPct','goodput'})]; %#ok<AGROW>
        end
    end
end
writetable(DEC, fullfile(C.outTabV4, 'V3_fixedH_decode.csv'));
writetable(REG, fullfile(C.outTabV4, 'V3_fixedH_decode_regime.csv'));
L = cell2table(LOGrows, 'VariableNames', {'dataset','H','frame','Rinfo','ok'});
writetable(L, fullfile(C.outTabV4, 'V3_fixedH_decode_log.csv'));

fprintf('\n完成：%s\n', C.outTabV4);
end
