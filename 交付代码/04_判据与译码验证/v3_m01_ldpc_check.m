function v3_m01_ldpc_check()
% M1：判据隐含门限 vs 速率匹配 LDPC 实测门限（零错误判据，与第 III-A 节锚定完全同链路）
C  = v3_config();
G  = load(fullfile(C.dataDir,'v3_f02_gmi.mat'));
S4 = load(fullfile(C.dataDir,'v3_sigma_step4.mat'));
hach = @(x) min(max(interp1(G.Sf, G.hf, min(max(x,G.Sf(1)),G.Sf(end)),'linear','extrap'),0), C.m);
gh = linspace(-6, 26, 1201); hh = cummax(hach(gh));
invh = @(H) interp1(hh, gh, H, 'linear', 'extrap');

t = S4.trueTe(:); mu = S4.muTe(:); sg = S4.sigTe(:);
g = mu - C.margin - C.kDefault*sg;
Hv = min(C.m, hach(g));
prs = unique(round(Hv*2)/2); prs = prs(prs >= 1 & prs <= 8);
if numel(prs) > 5, prs = prs(round(linspace(1, numel(prs), 5))); end

RATES = [1/4 1/3 2/5 1/2 3/5 2/3 3/4 4/5 5/6 8/9 9/10];
fprintf('%-5s %-3s %-8s %-7s %-9s %-9s %-8s\n','H','m','r_target','r_code','g_crit','g_act','bias');
rows = {};
for k = 1:numel(prs)
  Hk = prs(k); mk = 2*max(1, ceil(Hk/2));
  rt = Hk*C.rFEC/mk; [~, ir] = min(abs(RATES - rt)); rc = RATES(ir);
  gc = invh(Hk);
  ga = zeroErrThr(2^mk, rc, gc);
  rows(end+1,:) = {Hk, mk, rt, rc, gc, ga, ga-gc};
  fprintf('%-5.1f %-3d %-8.3f %-7.3f %-9.2f %-9.2f %+7.2f\n', Hk, mk, rt, rc, gc, ga, ga-gc);
end
T = cell2table(rows,'VariableNames',{'H','m','r_target','r_code','gamma_crit','gamma_act','bias_dB'});
writetable(T, fullfile(C.outTab,'V3_M01_ldpc_bias.csv'));
b = cell2mat(rows(:,7)); ok = isfinite(b);
if any(ok)
  fprintf('\n有效点 %d | 平均偏差 %+.2f dB（正=判据乐观）| 范围 %+.2f ~ %+.2f dB\n', ...
      sum(ok), mean(b(ok)), min(b(ok)), max(b(ok)));
else
  fprintf('\n全部失败\n');
end
end

function gthr = zeroErrThr(M, rc, gc)
C = v3_config();
Hm = dvbs2ldpc(rc);
enc = comm.LDPCEncoder(Hm);
dec = comm.LDPCDecoder(Hm,'OutputValue','Information part', ...
    'DecisionMethod','Soft decision','MaximumIterationCount',50);
N = size(Hm,2); K = N - size(Hm,1); Ncw = 20;
okf = @(s) noErr(s, M, enc, dec, K, N, Ncw);
lo = gc - 5; hi = gc + 8;
if ~okf(hi), gthr = NaN; return; end
if okf(lo), gthr = lo; return; end
for it = 1:7
  mid = (lo+hi)/2;
  if okf(mid), hi = mid; else, lo = mid; end
end
gthr = hi;
end

function t = noErr(snr, M, enc, dec, K, N, Ncw)
t = true;
for c = 1:Ncw
  info = randi([0 1], K, 1);
  cw = enc(info); cw = cw(1:N);
  sym = qammod(cw, M, 'InputType','bit', 'UnitAveragePower', true);
  y = awgn(sym, snr, 'measured');
  llr = qamdemod(y, M, 'OutputType','llr', 'UnitAveragePower', true, ...
                 'OutputDataType','double');
  if ~isequal(dec(llr(:)), info), t = false; return; end
end
end
