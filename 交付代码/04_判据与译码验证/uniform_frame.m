function ok = uniform_frame(M, r, snr, maxIter)
persistent CC
if isempty(CC), CC = containers.Map(); end
key = sprintf('%.4f', r);
if ~isKey(CC,key)
  H = dvbs2ldpc(r);
  S.enc = ldpcEncoderConfig(H); S.cfg = ldpcDecoderConfig(H);
  S.N = size(H,2); S.K = S.N - size(H,1);
  CC(key) = S;
end
S = CC(key); m = log2(M);
info = randi([0 1], S.K, 1);
cw = ldpcEncode(info, S.enc); cw = cw(:);
nsym = S.N/m;
bits = reshape(cw, m, nsym).';
idx = bits * (2.^(m-1:-1:0)).';
qc = qammod(0:2^m-1, 2^m, 'gray', 'UnitAveragePower', true);
x = qc(idx+1); x = x(:);
nv = 10^(-snr/10);
y = x + sqrt(nv/2)*(randn(size(x)) + 1i*randn(size(x)));
llr = qamdemod(y, 2^m, 'gray', 'UnitAveragePower', true, 'OutputType','llr','NoiseVariance',nv);
hat = ldpcDecode(llr, S.cfg, maxIter);
ok = all(hat(1:S.K) == info);
end
