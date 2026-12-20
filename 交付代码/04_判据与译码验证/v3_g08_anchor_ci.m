function v3_g08_anchor_ci()
% V3_G08_ANCHOR_CI  给 LDPC 锚点补置信区间
%   在每个调制"实测门限 ±0.5 dB"三点上各跑 N 个码字，给出 FER 的 Wilson 95% 区间，
%   再由两端 CI 曲线插值出"门限"的 95% 区间（即 FER=1e-2 的交点范围）。
%
%   输出 tables/V3_G08_anchor_ci.csv

C   = v3_config();
Rc  = C.rFEC;
rng(20261105);
N   = 60;                      % 每点码字数
CMP = readtable(fullfile(C.outTab,'V3_G05_ldpc_compare.csv'));

H   = dvbs2ldpc(Rc); Nc = size(H,2); K = Nc - size(H,1);
enc = comm.LDPCEncoder(H);
dec = comm.LDPCDecoder(H, 'OutputValue','Information part', 'MaximumIterationCount', 50);

Ms = [4 16 64 256];
rows = {};
for ii = 1:numel(Ms)
    M = Ms(ii); m = log2(M); nSym = Nc/m;
    r = CMP(CMP.M == M, :);
    assert(~isempty(r), '缺少 %d-QAM 的门限', M);
    thr = r.Measured_dB(1);
    pts = thr + [-0.5 0 0.5];
    fprintf('\n=== %d-QAM（实测门限 %.2f dB，每点 %d 码字）===\n', M, thr, N);
    for s = pts
        N0 = 10^(-s/10); nErr = 0;
        for cw = 1:N
            info = randi([0 1], K, 1);
            code = enc(info);
            sym  = qammod(code, M, 'InputType','bit','UnitAveragePower',true);
            y    = sym + sqrt(N0/2)*(randn(nSym,1) + 1j*randn(nSym,1));
            llr  = qamdemod(y, M, 'OutputType','llr','UnitAveragePower',true,'NoiseVariance',N0);
            hat  = dec(llr);
            if any(hat ~= info), nErr = nErr + 1; end
        end
        fer = nErr/N;
        [wl, wu] = wilson(nErr, N, 0.05);
        fprintf('  SNR %5.2f dB | 错误 %2d/%d | FER %.3f  Wilson [%.3f, %.3f]\n', s, nErr, N, fer, wl, wu);
        rows(end+1,:) = {M, s, N, nErr, fer, wl, wu};
    end
end
T = cell2table(rows, 'VariableNames', {'M','EsN0_dB','nCW','nErr','FER','wilson_lo','wilson_hi'});
writetable(T, fullfile(C.outTab,'V3_G08_anchor_ci.csv'));

% ---- 门限的 95% 区间（对 FER 与两端 CI 分别插值）----
fprintf('\n=== 门限及其 95%% 区间 ===\n');
rows2 = {};
for M = Ms
    s = T(T.M==M,:); s = sortrows(s,'EsN0_dB');
    g  = crossThr(s.EsN0_dB, s.FER,          1e-2);
    gl = crossThr(s.EsN0_dB, s.wilson_lo,    1e-2);
    gu = crossThr(s.EsN0_dB, s.wilson_hi,    1e-2);
    fprintf('  %3d-QAM: %.2f dB, 95%% 区间 [%s, %s]\n', M, g, num2str(gl,'%.2f'), num2str(gu,'%.2f'));
    rows2(end+1,:) = {M, g, gl, gu};
end
T2 = cell2table(rows2, 'VariableNames', {'M','thr_dB','thr_lo','thr_hi'});
writetable(T2, fullfile(C.outTab,'V3_G08_thr_ci.csv'));
end

function g = crossThr(x, y, lvl)
  g = NaN;
  [x, o] = sort(x); y = y(o);
  for i = 1:numel(x)-1
    if (y(i)-lvl)*(y(i+1)-lvl) <= 0 && y(i) ~= y(i+1)
      a = max(y(i),1e-6); b = max(y(i+1),1e-6);
      t = (log(lvl)-log(a))/(log(b)-log(a));
      g = x(i) + t*(x(i+1)-x(i)); return
    end
  end
end

function [lo, hi] = wilson(k, n, alpha)
  p = k/n; z = 1.959964;
  den = 1 + z^2/n;
  c = (p + z^2/(2*n))/den;
  h = z*sqrt(p*(1-p)/n + z^2/(4*n^2))/den;
  lo = max(0, c-h); hi = min(1, c+h);
end
