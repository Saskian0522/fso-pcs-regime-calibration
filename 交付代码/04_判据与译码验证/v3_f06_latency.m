function v3_f06_latency(NSEED, NROUND)
% V3_F06_LATENCY  【同口径·交错重复】GRU / LSTM / 1D-CNN / MLP 推理时延复测
%
%  为什么需要"交错重复"：
%   初次按"一个网络测完再测下一个"的顺序跑了两遍，GRU/LSTM 的排序直接翻转
%   （第1遍 GRU 1.56 < LSTM 1.90 ms；第2遍 GRU 1.89 > LSTM 1.59 ms）。
%   说明 657~873 参数的小网络在 MATLAB-CPU 上，墙钟时间被"调用/分配/调度"的固定开销
%   （~1 ms 量级）与机器负载漂移主导，单次测量的排序不可信。因此本脚本：
%     · 每轮把所有网络按**随机顺序**各测一次（同一时间窗、同样负载）；
%     · 重复 NROUND 轮，取**中位数与 IQR**，并做**同轮配对差**与符号秩检验；
%     · 同时给出与平台无关的**乘加量 MAC**，这才是 DSP/FPGA 上的可比量。
%
%  口径（可直接写进论文）：
%    · 训练与推理都显式 'ExecutionEnvironment','cpu'；GPU 全程禁用；
%    · 网络结构与 step10 一致（make_net），rng 同 5500+100*m+s，只训前 NSEED 个种子测时；
%    · (A) timeit 单帧   = 稳态单帧延迟； (B) 逐帧循环/帧 = 连续 200 帧逐次调用的均摊；
%    · (C) 批量均摊/帧   = 1080 帧一次调用 /1080（吞吐口径）。
%
%  用法： v3_f06_latency            % 1 个种子, 9 轮交错（约 2~4 分钟）
%         v3_f06_latency(1, 15)     % 更多轮次，统计更稳

if nargin < 1 || isempty(NSEED),  NSEED  = 1; end
if nargin < 2 || isempty(NROUND), NROUND = 9; end
C = v3_config();
S = load(C.fDS); D = S.D;  W = D.W;
fprintf('\n===== V3_F06 同口径·交错重复时延复测 =====\n');
fprintf('每网训练 %d 个种子；交错重复 %d 轮；GPU 全程禁用\n', NSEED, NROUND);

names = {'GRU','LSTM','1D-CNN','MLP'};  nM = numel(names);
nFrame = numel(D.test.Xcell);  LOOPN = 200;

opts = trainingOptions('adam','MaxEpochs',C.train.EPOCHS,'MiniBatchSize',C.train.BATCH, ...
  'Shuffle','every-epoch','Verbose',false,'Plots','none', ...
  'InitialLearnRate',C.train.LR0,'LearnRateSchedule','piecewise', ...
  'LearnRateDropFactor',C.train.DropFactor,'LearnRateDropPeriod',C.train.DropPeriod, ...
  'ExecutionEnvironment','cpu');

%% ---------- 1) 训练（只用于测时） ----------
nets = cell(nM,1); X1s = cell(nM,1); Xbs = cell(nM,1);
nPar = zeros(nM,1); nMAC = zeros(nM,1); rmseV = zeros(nM,1);
for m = 1:nM
  nm = names{m}; isFeat = strcmp(nm,'MLP');
  layers = make_net(nm, W);
  for s = 1:NSEED
    fprintf('  训练 %-7s seed%d ...\n', nm, s);
    rng(5500+100*m+s);
    if isFeat
      net = trainNetwork(D.train.X, D.train.y, layers, opts);
      X1s{m} = D.test.X(1,:);  Xbs{m} = D.test.X;
    else
      net = trainNetwork(D.train.Xcell, D.train.y, layers, opts);
      X1s{m} = {D.test.Xcell{1}};  Xbs{m} = D.test.Xcell;
    end
    yh = predict(net, Xbs{m}, 'ExecutionEnvironment','cpu')*D.normSd + D.normMu;
    rmseV(m) = sqrt(mean((D.test.y*D.normSd+D.normMu - yh).^2));
    nPar(m) = count_params(net);
  end
  nets{m} = net;  nMAC(m) = count_mac(nm, W, 8);
end

%% ---------- 2) 预热 ----------
fprintf('  预热 ...\n');
for k = 1:3
  for m = 1:nM
    predict(nets{m}, X1s{m}, 'ExecutionEnvironment','cpu');
  end
end

%% ---------- 3) 交错重复测量 ----------
latA = zeros(nM,NROUND); latB = zeros(nM,NROUND); latC = zeros(nM,NROUND);
rng(20261105);
for r = 1:NROUND
  ord = randperm(nM);
  for m = ord
    latA(m,r) = timeit(@() predict(nets{m}, X1s{m}, 'ExecutionEnvironment','cpu'))*1000;
    tic;
    for ii = 1:LOOPN
      if strcmp(names{m},'MLP'), predict(nets{m}, D.test.X(ii,:), 'ExecutionEnvironment','cpu');
      else,                      predict(nets{m}, {D.test.Xcell{ii}}, 'ExecutionEnvironment','cpu'); end
    end
    latB(m,r) = toc/LOOPN*1000;
    tic; predict(nets{m}, Xbs{m}, 'ExecutionEnvironment','cpu'); latC(m,r) = toc/nFrame*1000;
  end
  fprintf('  round %d/%d done\n', r, NROUND);
end

%% ---------- 4) 统计 ----------
medA = reshape(median(latA,2),nM,1); q25A = reshape(prctile(latA,25,2),nM,1); q75A = reshape(prctile(latA,75,2),nM,1);
medB = reshape(median(latB,2),nM,1); medC = reshape(median(latC,2),nM,1);

T = table(string(names)', nPar, nMAC, rmseV, medA, q25A, q75A, medB, medC, ...
  'VariableNames',{'Method','Params','MAC_per_frame','RMSE_dB_1seed', ...
  'latA_timeit_median_ms','latA_q25','latA_q75','latB_loop_per_frame_ms','latC_batch_per_frame_ms'});
disp(T);
writetable(T, fullfile(C.outTab,'V3_F06_latency_cpu.csv'));

prow = {};
for m = 2:nM
  dA = latA(m,:) - latA(1,:);  dB = latB(m,:) - latB(1,:);
  ciA = prctile(dA,[2.5 97.5]);
  pA = signrank(latA(m,:), latA(1,:));
  prow(end+1,:) = {names{m}, names{1}, median(dA), ciA(1), ciA(2), pA, ...
    median(dB), prctile(dB,2.5), prctile(dB,97.5)}; %#ok<AGROW>
end
Tp = cell2table(prow,'VariableNames',{'netA','netB','medDiffA_ms','diffA_lo','diffA_hi', ...
  'signrank_p_A','medDiffB_ms','diffB_lo','diffB_hi'});
disp(Tp);
writetable(Tp, fullfile(C.outTab,'V3_F06_latency_paired.csv'));

rel = table(string(names)', 100*(nPar/nPar(1)-1), 100*(nMAC/nMAC(1)-1), ...
  'VariableNames',{'Method','dParams_pct','dMAC_pct'});
disp(rel);
writetable(rel, fullfile(C.outTab,'V3_F06_latency_relative.csv'));
writetable(array2table(latA,'VariableNames',compose('r%d',1:NROUND)), fullfile(C.outTab,'V3_F06_latency_rawA.csv'));
writetable(array2table(latB,'VariableNames',compose('r%d',1:NROUND)), fullfile(C.outTab,'V3_F06_latency_rawB.csv'));

ng = 0; gname = 'n/a';
try, ng = gpuDeviceCount; if ng>0, g = gpuDevice; gname = g.Name; end, catch, ng=0; end
fid = fopen(fullfile(C.outTab,'V3_F06_environment.txt'),'w');
fprintf(fid,'MATLAB %s / %s\n', version, computer);
fprintf(fid,'GPU detected: %d (%s) -- FORCED CPU, unused\n', ng, gname);
fprintf(fid,'Protocol: interleaved randomized order, %d rounds, median with IQR, paired signrank vs GRU\n', NROUND);
fprintf(fid,'Training: cpu, %d epochs, batch %d, lr %.3f x%.1f/%d, %d seed(s) per net\n', ...
  C.train.EPOCHS, C.train.BATCH, C.train.LR0, C.train.DropFactor, C.train.DropPeriod, NSEED);
fprintf(fid,'(A) timeit single W=%d sequence; (B) %d-frame real-time loop; (C) 1080-frame batch\n', W, LOOPN);
fprintf(fid,'60 Hz frame budget = 16.67 ms\n');
fclose(fid);

%% ---------- 5) 图 ----------
f = figure('Color','w','Position',[80 80 1020 480]); ax = axes(f); hold(ax,'on');
x = 1:nM; w = 0.26;
bar(ax, x-w, medA, w, 'FaceColor', C.P.blue,   'EdgeColor','none');
bar(ax, x,   medB, w, 'FaceColor', C.P.orange, 'EdgeColor','none');
bar(ax, x+w, medC, w, 'FaceColor', C.P.green,  'EdgeColor','none');
errorbar(ax, x-w, medA, medA-q25A, q75A-medA, 'k', 'LineStyle','none', 'CapSize',6);
yline(ax, 16.67, '--', 'Color', C.P.red, 'LineWidth',1.6);
text(ax, 0.62, 19, '60 Hz frame budget = 16.67 ms', 'Color', C.P.red, 'FontSize',9);
set(ax,'YScale','log','XTick',x,'XTickLabel',names); ylim(ax,[1e-2 45]);
ylabel(ax,'Inference latency per frame (ms, log)'); xlabel(ax,'Network');
legend(ax,{'A: timeit single frame','B: real-time loop per frame','C: batch amortised'}, ...
  'Location','northwest','Box','off','FontSize',8);
title(ax,sprintf('CPU inference latency, interleaved %d rounds (median, IQR bars)', NROUND));
v3_style_axes(ax,C); v3_save(f,C,'V3_F18_Latency'); close(f);

f = figure('Color','w','Position',[80 80 860 470]); ax = axes(f); hold(ax,'on');
cols = [C.P.red; C.P.orange; C.P.sky; C.P.purple];
for m = 1:nM
  scatter(ax, nMAC(m), rmseV(m), 90+12*medA(m), cols(m,:), 'filled','MarkerFaceAlpha',0.75);
  text(ax, nMAC(m)*1.07, rmseV(m)+0.012, names{m}, 'FontSize',9);
end
set(ax,'XScale','log');
xlabel(ax,'MAC operations per frame (log)'); ylabel(ax,'Test RMSE (dB)');
title(ax,'Accuracy vs arithmetic cost (bubble \propto latency)');
v3_style_axes(ax,C); v3_save(f,C,'V3_F19_AccVsMAC'); close(f);

f = figure('Color','w','Position',[80 80 900 430]); ax = axes(f); hold(ax,'on');
for m = 1:nM
  jitter = 0.08*randn(1,NROUND);
  plot(ax, m+jitter, latA(m,:), 'o', 'Color', cols(m,:), 'MarkerFaceColor', cols(m,:), 'MarkerSize',5);
  plot(ax, [m-0.18 m+0.18], [medA(m) medA(m)], '-', 'Color', C.P.ink, 'LineWidth',2.2);
end
set(ax,'XTick',1:nM,'XTickLabel',names);
ylabel(ax,'timeit single frame (ms)'); xlabel(ax,'Network');
title(ax,sprintf('Run-to-run spread across %d interleaved rounds', NROUND));
v3_style_axes(ax,C); v3_save(f,C,'V3_F20_LatencySpread'); close(f);

fprintf('\n===== V3_F06 完成 =====\n');
end

%% ================= 子函数 =================
function layers = make_net(nm, W)
switch nm
  case 'GRU'
    layers=[sequenceInputLayer(1,'MinLength',W) ...
            gruLayer(8,'OutputMode','sequence') ...
            gruLayer(8,'OutputMode','last') ...
            fullyConnectedLayer(1) regressionLayer];
  case 'LSTM'
    layers=[sequenceInputLayer(1,'MinLength',W) ...
            lstmLayer(8,'OutputMode','sequence') ...
            lstmLayer(8,'OutputMode','last') ...
            fullyConnectedLayer(1) regressionLayer];
  case '1D-CNN'
    layers=[sequenceInputLayer(1,'MinLength',W) ...
            convolution1dLayer(3,16,'Padding','same') reluLayer ...
            globalAveragePooling1dLayer fullyConnectedLayer(1) regressionLayer];
  case 'MLP'
    layers=[featureInputLayer(W) fullyConnectedLayer(16) reluLayer ...
            fullyConnectedLayer(1) regressionLayer];
end
end

function nP = count_params(net)
nP = 0;
for i = 1:numel(net.Layers)
  L = net.Layers(i);
  for fn = {'Weights','Bias','InputWeights','RecurrentWeights'}
    if isprop(L, fn{1}), nP = nP + numel(L.(fn{1})); end
  end
end
end

function nMAC = count_mac(nm, W, H)
switch nm
  case 'GRU'
    nMAC = (3*H*(1+H) + 6*H^2)*W + H;
  case 'LSTM'
    nMAC = (4*H*(1+H) + 8*H^2)*W + H;
  case '1D-CNN'
    nMAC = 3*1*16*W + 16;
  case 'MLP'
    nMAC = W*16 + 16;
end
end
