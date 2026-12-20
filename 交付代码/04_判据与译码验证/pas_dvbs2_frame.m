function [ok, rUsed, HA, info] = pas_dvbs2_frame(M, H, snr, rates)
% PAS_DVBS2_FRAME  单帧 PAS（DVB-S2 LDPC + CCDM 理想分布匹配 + 成形 M-QAM）
%
%   输入：M 星座阶数，H 目标符号熵（bit/符号），snr 真实 SNR（Es/N0, dB）
%   输出：ok 译码是否成功；rUsed 实际码率；HA 每轴幅度熵；info 诊断
%
%   记账：n=N/m 符号；幅度位 (m-2)n，符号位 2n，系统位 K=r*N
%         sys_sign = K-(m-2)n 必须是 [0,2n]；HA=(H-sys_sign/n)/2 必须 <= m/2-1
%   2026-11-26

persistent CACHE
if isempty(CACHE), CACHE = containers.Map(); end
if nargin < 4 || isempty(rates), rates = [3/4 4/5 5/6 8/9 9/10]; end

m    = log2(M);
ab   = m/2 - 1;            % 每轴幅度位数
Klev = 2^ab;
n    = 64800/m;
ampn = (m-2)*n;

% ---- 选满足约束的最小码率 ----
rmin = max(H/m, (m-2)/m);
cand = rates(rates >= rmin - 1e-9);
if isempty(cand)
    ok = false; rUsed = NaN; HA = NaN; info = 'no_rate'; return
end
r = min(cand);
key = sprintf('%.4f', r);
if ~isKey(CACHE, key)
    Hc = dvbs2ldpc(r);
    S.H = Hc;
    S.enc = ldpcEncoderConfig(Hc);
    S.cfg = ldpcDecoderConfig(Hc);
    S.N = size(Hc,2);
    S.K = S.N - size(Hc,1);
    S.rates = rates;
    CACHE(key) = S;
end
S = CACHE(key);
N = S.N; K = S.K;

sys_sign = K - ampn;
if sys_sign < 0 || sys_sign > 2*n
    ok = false; rUsed = r; HA = NaN; info = 'sign_over'; return
end
HA = (H - sys_sign/n)/2;
if HA < 0 || HA > ab
    ok = false; rUsed = r; HA = HA; info = 'HA_range'; return
end

% ---- CCDM 理想分布匹配：按目标组成随机排列（与随机索引输出同分布）----
a_raw = 2*(0:Klev-1)+1;
a_lev = a_raw / sqrt(mean(2*a_raw.^2));
p = exp(-nu_solve(a_lev, HA) * a_lev.^2);  p = p/sum(p);
ratio = n*p; nvec = floor(ratio); remn = n - sum(nvec);
[~, ord] = sort(ratio - nvec, 'descend');
nvec(ord(1:remn)) = nvec(ord(1:remn)) + 1;

lab = cell(1,2);
ampbits = cell(1,2);
for ax = 1:2
    seq = repelem(0:Klev-1, nvec); seq = seq(randperm(n));
    lab{ax} = seq;
    b = zeros(ab, n);
    for k = 1:ab
        b(k,:) = bitget(seq, ab-k+1)';
    end
    ampbits{ax} = b(:);
end

sysbits = [ampbits{1}; ampbits{2}; randi([0 1], sys_sign, 1)];
cw = ldpcEncode(sysbits, S.enc);

% ---- 组装符号：幅度来自 DM，符号位来自码字 ----
slots = [cw(ampn+1:K); cw(K+1:N)];        % 2n 个
sI = slots(1:n); sQ = slots(n+1:2*n);
x  = (1-2*sI).*a_lev(lab{1}+1)' + 1i*((1-2*sQ).*a_lev(lab{2}+1)');
x  = x(:);
Es = mean(abs(x).^2);
nv = Es * 10^(-snr/10);
y  = x + sqrt(nv/2)*(randn(size(x)) + 1i*randn(size(x)));

% ---- max-log LLR（枚举 2^m 点）----
[pts, bmap] = const_map(M, a_lev);
d2 = abs(y - pts).^2;                      % n x 2^m（pts 为行向量）
LLR = zeros(n, m);
for k = 1:m
    m0 = min(d2(:, bmap(:,k)==0), [], 2);
    m1 = min(d2(:, bmap(:,k)==1), [], 2);
    LLR(:,k) = (m1 - m0)/nv;
end
llr = [reshape(LLR(:,1:ab).', [], 1);
       reshape(LLR(:,ab+1:2*ab).', [], 1);
       LLR(:,m-1); LLR(:,m)];

hat = ldpcDecode(llr, S.cfg, 25);
ok  = all(hat(1:K) == sysbits);
rUsed = r; info = 'ok';
end

% ================= 子函数 =================
function nu = nu_solve(a, Ht)
lo = 0; hi = 100;
for it = 1:60
    mid = (lo+hi)/2;
    w = exp(-mid*a.^2); pp = w/sum(w);
    h = -sum(pp.*log2(pp));
    if h > Ht, lo = mid; else, hi = mid; end
end
nu = (lo+hi)/2;
end

function [pts, bmap] = const_map(M, a_lev)
m = log2(M); ab = m/2-1; Kl = 2^ab;
nb = 2^m;
pts = zeros(1, nb); bmap = zeros(nb, m);
idx = 0;
for aI = 0:Kl-1
  for aQ = 0:Kl-1
    for sI = 0:1
      for sQ = 0:1
        idx = idx + 1;
        pts(idx) = (1-2*sI)*a_lev(aI+1) + 1i*(1-2*sQ)*a_lev(aQ+1);
        % 位序：[aI 的 ab 位][aQ 的 ab 位][sI][sQ]
        b1 = zeros(1,ab); b2 = zeros(1,ab);
        for k = 1:ab
          b1(k) = bitget(aI, ab-k+1);
          b2(k) = bitget(aQ, ab-k+1);
        end
        bmap(idx,:) = [b1 b2 sI sQ];
      end
    end
  end
end
end
