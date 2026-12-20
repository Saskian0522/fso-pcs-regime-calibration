function [ok, Rreal, info] = pas_dvbs2_eq(M, H, snr, r)
% PAS_DVBS2_EQ  Equal-average-power PAS single frame (DVB-S2 LDPC +
% ideal CCDM + shaped M-QAM).
%
% This is the equal-average-power counterpart of PAS_DVBS2.  The
% amplitude levels are normalized using the shaped probability
% distribution (the same normalization used in the achievable-rate
% table), so the average symbol energy of every (M,H) constellation is
% one.  The AWGN variance is then fixed at 10^(-snr/10), exactly as in
% uniform_frame; the PCS and MCS arms therefore use the same average
% transmitted power and the same noise variance at a given SNR.
%
% Constraints (fixed code rate r):
%   sys_sign = K-(m-2)n in [0,2n]
%   HA = (H-2)/2 in [0, m/2-1]
%   Rreal = (2n*HA + sys_sign)/n

if nargin < 4 || isempty(r), r = 5/6; end
persistent CACHE
if isempty(CACHE), CACHE = containers.Map(); end

m    = log2(M);
ab   = m/2 - 1;
Klev = 2^ab;
key  = sprintf('%.4f', r);
if ~isKey(CACHE, key)
    Hc = dvbs2ldpc(r);
    S.enc = ldpcEncoderConfig(Hc);
    S.cfg = ldpcDecoderConfig(Hc);
    S.N = size(Hc,2);  S.K = S.N - size(Hc,1);
    CACHE(key) = S;
end
S = CACHE(key);
N = S.N;  K = S.K;
n    = N/m;
ampn = (m-2)*n;
sys_sign = K - ampn;

if sys_sign < 0 || sys_sign > 2*n
    ok = false; Rreal = NaN; info = sprintf('sign_over(%d)', sys_sign); return
end
HA = (H - 2)/2;
if HA < 0 || HA > ab + 1e-9
    ok = false; Rreal = NaN; info = sprintf('HA_range(%.2f)', HA); return
end
HA = min(max(HA, 0), ab);
Rreal = (2*n*HA + sys_sign)/n;

% ---- DM: random composition according to the target marginal ----
if ab == 0
    lab = {zeros(n,1), zeros(n,1)}; ampbits = {[], []};
    a_lev = 1;
else
    a_raw = 2*(0:Klev-1)+1;
    % Start from the fixed-level-set normalization only as a numerical
    % scale for solving the target distribution.
    a_lev = a_raw / sqrt(mean(2*a_raw.^2));
    a_lev = a_lev(:);
    nu = nu_solve(a_lev, HA);
    p  = exp(-nu*a_lev.^2); p = p/sum(p);
    % Normalize the actual constellation to unit average symbol energy
    % under its shaped distribution.  This matches the rate table.
    a_lev = a_lev / sqrt(2*sum(p.*a_lev.^2));
    ratio = n*p; nvec = floor(ratio); rem = n - sum(nvec);
    [~,ord] = sort(ratio-nvec,'descend');
    nvec(ord(1:rem)) = nvec(ord(1:rem)) + 1;
    lab = cell(1,2); ampbits = cell(1,2);
    for ax = 1:2
        seq = repelem(0:Klev-1, nvec); seq = seq(randperm(n));
        lab{ax} = seq(:);
        b = zeros(ab, n);
        for k = 1:ab, b(k,:) = bitget(seq, ab-k+1)'; end
        ampbits{ax} = b(:);
    end
end

sysbits = [ampbits{1}; ampbits{2}; randi([0 1], max(sys_sign,0), 1)];
if numel(sysbits) ~= K, sysbits = [sysbits; zeros(K-numel(sysbits),1)]; end
cw = ldpcEncode(sysbits(:), S.enc);
cw = cw(:);

slots = [cw(ampn+1:K); cw(K+1:N)];
slots = slots(:);
sI = slots(1:n); sQ = slots(n+1:2*n);
sI = sI(:); sQ = sQ(:);
if ab == 0
    aI = ones(n,1); aQ = ones(n,1); a_lev = 1;
else
    aI = lab{1}(:)+1; aQ = lab{2}(:)+1;
end
x = (1-2*sI).*a_lev(aI) + 1i*((1-2*sQ).*a_lev(aQ));
x = x(:);
% Equal-average-power control: fixed noise variance, not Es-scaled.
% (The constellation levels are already normalized to E[|x|^2]=1.)
nv = 10^(-snr/10);
y  = x + sqrt(nv/2)*(randn(size(x)) + 1i*randn(size(x)));

[pts,bmap] = const_map(M, a_lev);
d2  = abs(y - pts).^2;
LLR = zeros(n, m);
for k = 1:m
    LLR(:,k) = (min(d2(:,bmap(:,k)==1),[],2) - min(d2(:,bmap(:,k)==0),[],2))/nv;
end
if ab == 0
    llr = [LLR(:,m-1); LLR(:,m)];
else
    llr = [reshape(LLR(:,1:ab).',[],1); reshape(LLR(:,ab+1:2*ab).',[],1); LLR(:,m-1); LLR(:,m)];
end
hat = ldpcDecode(llr, S.cfg, 20);
ok = all(hat(1:K) == sysbits);
info = 'ok';
end

function nu = nu_solve(a,Ht)
lo=0; hi=100;
for it=1:60
    mid=(lo+hi)/2; w=exp(-mid*a.^2); pp=w/sum(w);
    if -sum(pp.*log2(pp)) > Ht, lo=mid; else, hi=mid; end
end
nu=(lo+hi)/2;
end

function [pts,bmap] = const_map(M, a_lev)
m=log2(M); ab=m/2-1; Kl=2^ab; nb=2^m;
pts=zeros(1,nb); bmap=zeros(nb,m); idx=0;
for aI=0:Kl-1
  for aQ=0:Kl-1
    for sI=0:1
      for sQ=0:1
        idx=idx+1;
        pts(idx)=(1-2*sI)*a_lev(aI+1)+1i*(1-2*sQ)*a_lev(aQ+1);
        b1=zeros(1,ab); b2=zeros(1,ab);
        for k=1:ab, b1(k)=bitget(aI,ab-k+1); b2(k)=bitget(aQ,ab-k+1); end
        bmap(idx,:)=[b1 b2 sI sQ];
      end
    end
  end
end
end
