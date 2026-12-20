function v3_g05_ldpc_anchor()
% V3_G05_LDPC_ANCHOR  【P1-6】真实 LDPC 译码门限 vs 熵/互信息判据
%
%  目的：验证正文“帧成功判据”的可信度。做法：
%    对 M ∈ {16,64,256} 均匀 QAM（Gray 映射）+ DVB-S2 5/6 LDPC（N=64800），
%    在 AWGN 上扫 SNR，测 FER；取 FER = 1e-2 的 SNR 作为实测门限，
%    再与三种预测比较：
%      (a) 香农：m*Rc = log2(1+gamma)
%      (b) 互信息判据：MI_M(gamma) = m*Rc
%      (c) BICM 判据(GMI)：GMI_M(gamma) = m*Rc
%    （MI/GMI 曲线取自已归档 v3_f02_gmi.mat 的同一套蒙特卡洛表）
%
%  输出：tables/V3_G05_ldpc_anchor.csv

C    = v3_config();
Rc   = 5/6;
rng(20261105);

G2 = load(fullfile(C.dataDir,'v3_f02_gmi.mat'));
fprintf('gmi mat 字段: %s\n', strjoin(fieldnames(G2)', ', '));

H    = dvbs2ldpc(Rc);
N    = size(H,2);  K = N - size(H,1);
enc  = comm.LDPCEncoder(H);
dec  = comm.LDPCDecoder(H, 'OutputValue','Information part', ...
        'MaximumIterationCount', 50);

Ms  = [16 64 256];
snrRange = {9.0:0.5:12.0, 15.0:0.5:18.5, 20.5:0.5:24.0};
rows = {};
for ii = 1:numel(Ms)
    M = Ms(ii); m = log2(M);
    assert(mod(N,m)==0, '码长不能被 m 整除');
    nSym = N/m;
    fprintf('\n=== %d-QAM, 5/6 LDPC (N=%d, K=%d, %d 符号/码字) ===\n', M, N, K, nSym);
    EsN0 = snrRange{ii};
    for s = EsN0
        N0 = 10^(-s/10);                    % Es = 1
        nCW = 0; nErr = 0; bitsErr = 0; bitsTot = 0;
        maxCW = 40;
        while nCW < maxCW
            info = randi([0 1], K, 1);
            cw   = enc(info);
            sym  = qammod(cw, M, 'InputType','bit', 'UnitAveragePower',true);
            y    = sym + sqrt(N0/2)*(randn(nSym,1) + 1j*randn(nSym,1));
            llr  = qamdemod(y, M, 'OutputType','llr', 'UnitAveragePower',true, ...
                            'NoiseVariance', N0);
            hat  = dec(llr);
            nCW = nCW + 1;
            e   = sum(hat ~= info);
            bitsErr = bitsErr + e;  bitsTot = bitsTot + K;
            if e > 0, nErr = nErr + 1; end
            if nCW >= 12 && nErr >= 3        % 提早停止（FER 已可估）
                break
            end
            if nCW >= 12 && nErr == 0 && nCW >= 20
                break
            end
        end
        fer = nErr/nCW; ber = bitsErr/bitsTot;
        fprintf('  SNR %5.1f dB | CW %2d | FER %.3f | BER %.2e\n', s, nCW, fer, ber);
        rows(end+1,:) = {M, m*Rc, s, nCW, nErr, fer, ber};
    end
end

T = cell2table(rows, 'VariableNames', {'M','bits_per_sym','EsN0_dB','nCW','nErr','FER','BER'});
writetable(T, fullfile(C.outTab,'V3_G05_ldpc_anchor.csv'));
fprintf('\nsaved tables/V3_G05_ldpc_anchor.csv (%d 行)\n', height(T));

% ---- 实测门限（线性插值到 FER=1e-2）----
fprintf('\n=== 实测门限（FER = 1e-2, 对数插值）===\n');
for M = Ms
    sub = sortrows(T(T.M==M,:), 'EsN0_dB');
    s = sub.EsN0_dB; f = sub.FER;
    g = NaN;
    for i = 1:numel(s)-1
        if (f(i)-1e-2)*(f(i+1)-1e-2) <= 0 && f(i) ~= f(i+1)
            t = (log(1e-2)-log(max(f(i),1e-6))) / (log(max(f(i+1),1e-6))-log(max(f(i),1e-6)));
            g = s(i) + t*(s(i+1)-s(i));
            break
        end
    end
    fprintf('  %3d-QAM: gamma_th(FER=1e-2) = %.2f dB\n', M, g);
end
end
