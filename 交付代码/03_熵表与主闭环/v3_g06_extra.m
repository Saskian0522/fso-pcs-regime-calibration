function v3_g06_extra()
% V3_G06_EXTRA  补充实验：
%   1) 4-QAM 的 LDPC 锚点（补全判决表）
%   2) 离散 MCS 基线（同一熵表、同一测试集、同一闭环判据）
%
%  离散基线定义：把可选熵限制为离散档 H_d ∈ {2,3,4,5,6,7,8}（近似“跳档调制+MCS”），
%  发送端仍按退避门限查表，但只能取不超过 h_ach(γ_th) 的最大档；
%  于是同一判据下比较“连续选熵”与“离散选档”的净吞吐差距。

C = v3_config();
rng(20261105);
G2 = load(fullfile(C.dataDir,'v3_f02_gmi.mat'));
hach = @(s) min(max(interp1(G2.Sf, G2.hf, min(max(s,G2.Sf(1)), G2.Sf(end)), 'linear','extrap'),0), C.m);

%% ---------- 1) 4-QAM LDPC 锚点 ----------
Rc = C.rFEC;
H  = dvbs2ldpc(Rc); N = size(H,2); K = N - size(H,1);
enc = comm.LDPCEncoder(H);
dec = comm.LDPCDecoder(H, 'OutputValue','Information part', 'MaximumIterationCount', 50);
M = 4; m = 2; nSym = N/m;
fprintf('=== 4-QAM, 5/6 LDPC (N=%d, K=%d) ===\n', N, K);
rows = {};
for s = 3.5:0.5:6.5
  N0 = 10^(-s/10); nCW = 0; nErr = 0; bE = 0; bT = 0;
  while nCW < 40
    info = randi([0 1], K, 1);
    cw   = enc(info);
    sym  = qammod(cw, M, 'InputType','bit','UnitAveragePower',true);
    y    = sym + sqrt(N0/2)*(randn(nSym,1) + 1j*randn(nSym,1));
    llr  = qamdemod(y, M, 'OutputType','llr','UnitAveragePower',true,'NoiseVariance',N0);
    hat  = dec(llr);
    nCW = nCW + 1;
    e = sum(hat ~= info); bE = bE + e; bT = bT + K;
    if e > 0, nErr = nErr + 1; end
    if nCW >= 12 && nErr >= 3, break; end
    if nCW >= 20 && nErr == 0, break; end
  end
  fer = nErr/nCW; ber = bE/bT;
  fprintf('  SNR %4.1f dB | CW %2d | FER %.3f | BER %.2e\n', s, nCW, fer, ber);
  rows(end+1,:) = {M, m*Rc, s, nCW, nErr, fer, ber};
end
T4 = cell2table(rows, 'VariableNames', {'M','bits_per_sym','EsN0_dB','nCW','nErr','FER','BER'});
writetable(T4, fullfile(C.outTab,'V3_G06_ldpc_4qam.csv'));

% 4-QAM 门限
s = T4.EsN0_dB; f = T4.FER; g4 = NaN;
for i = 1:numel(s)-1
  if (f(i)-1e-2)*(f(i+1)-1e-2) <= 0 && f(i) ~= f(i+1)
    f1 = max(f(i),1e-6); f2 = max(f(i+1),1e-6);
    t = (log(1e-2)-log(f1))/(log(f2)-log(f1));
    g4 = s(i) + t*(s(i+1)-s(i)); break
  end
end
fprintf('4-QAM 实测门限 (FER=1e-2) = %.2f dB\n', g4);

%% ---------- 2) 离散 MCS 基线 ----------
D = readtable(fullfile(C.outTab,'decision_map.csv'));
Hd = 2:8;                                  % 离散熵档
h_cont = D.hpick;                          % 连续选熵（= min(m, hach(γ))）
h_disc = arrayfun(@(g) discPick(g, Hd, hach), D.gamma);
h_genie_c = hach(D.t);
h_genie_d = arrayfun(@(tt) discPick(tt, Hd, hach), D.t);

ok_c = h_cont  <= D.hach_t;
ok_d = h_disc  <= D.hach_t;
net_c = C.rFEC * h_cont  .* ok_c;
net_d = C.rFEC * h_disc  .* ok_d;
net_Gc = C.rFEC * h_genie_c .* (h_genie_c <= D.hach_t);
net_Gd = C.rFEC * h_genie_d .* (h_genie_d <= D.hach_t);

lv = {'weak','moderate','strong','very_strong'};
rows = {};
for L = 1:4
  idx = D.level == L;
  rows(end+1,:) = {lv{L}, mean(net_c(idx)), mean(net_d(idx)), mean(net_Gc(idx)), mean(net_Gd(idx)), ...
                   100*(mean(net_d(idx))/max(mean(net_c(idx)),eps) - 1)};
end
rows(end+1,:) = {'overall', mean(net_c), mean(net_d), mean(net_Gc), mean(net_Gd), ...
                 100*(mean(net_d)/mean(net_c) - 1)};
T = cell2table(rows, 'VariableNames', {'level','continuous','discrete','genie_cont','genie_disc','loss_pct'});
writetable(T, fullfile(C.outTab,'V3_G06_discrete_mcs.csv'));
fprintf('\n=== 连续选熵 vs 离散选档（bit/复符号）===\n');
disp(T);
end

function h = discPick(g, Hd, hach)
  a = hach(g);
  c = Hd(Hd <= a + 1e-9);
  if isempty(c), h = 0; else, h = max(c); end
end
