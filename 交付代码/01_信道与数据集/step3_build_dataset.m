function step3_build_dataset()
% =========================================================================
% 【期刊仿真 物理金标准 · Step3】构建 GRU 数据集（OFDM-PCS 系统）
% 读 Step1 物理 .mat 的 snrCoarse（SMF耦合后宽带有效SNR，对应PCS的
%   NGMI/FEC门限与MCS-码率选择），按【独立实现】的 split 分组：
%   - 滑动窗 W=10：用过去W帧预测下一帧，且只在每个实现内部开窗(不跨实现拼接)
%   - z-score 归一化参数(mu,sd)只用 train 集计算，再套到 val/test -> 无泄漏
% 产出：gru_dataset_phys.mat
%   D.train/val/test: Xcell(W×1 cell,喂GRU)、X(N×W矩阵,喂Linear-AR/KF)、
%                     y(归一化标签)、lid(档位)、imp(实现编号)
%   D.normMu/normSd/W/levels
% =========================================================================
clear; clc; close all;
% #######################################################################
% 【数据版本说明（2026-12-17 核对）】
%   稿件最终数据集 gru_dataset_phys.mat（train/val/test = 3456/864/1080）
%   来自 4 档 x 25 实现、train16/val4/test5 的 25 实现版本：
%     results\step01_物理信道_25实现_backup
%   （拷贝在 交付代码\07_数据与结果\01_信道mat）。
%   当前下一行 base 仍指向 results\step01_物理信道 —— 这是后来重跑的
%   50 实现（30/10/10）版本，不是稿件数据集。复现稿件数据集时请把
%   base 改为 results\step01_物理信道_25实现_backup（或 01_信道mat）。
% #######################################################################
base   = 'D:\ZK-GRU-FSO\stage1\matlab\期刊仿真_物理金标准\results\step01_物理信道';
outDir = 'D:\ZK-GRU-FSO\stage1\matlab\期刊仿真_物理金标准\results\step03_数据集';
levels = {'weak','moderate','strong','very_strong'};
W = 10;   % 综合 Pareto：同参数下 W10-H8 深衰比 W5-H8 准约 .1 dB，且 W5 需加大到 H32；锁定 W=10

%% ---------- 1) 读全部独立实现 ----------
nImpTot = 0; trainVals = []; nQuick = 0;
I = struct([]);
for li = 1:4
  dd = dir(fullfile(base,sprintf('%s_imp*.mat',levels{li})));
  for j = 1:numel(dd)
    S = load(fullfile(dd(j).folder,dd(j).name),'snrCoarse','split');
    nImpTot = nImpTot + 1;
    I(nImpTot).lid   = li;
    I(nImpTot).split = S.split;
    I(nImpTot).c     = S.snrCoarse(:)';
    if strcmp(S.split,'train')
      trainVals = [trainVals; S.snrCoarse(:)];   %#ok<AGROW>
    elseif strcmp(S.split,'quick')
      nQuick = nQuick + 1;
    end
  end
end
if isempty(trainVals)
  error('未找到 train 实现（可能 Step1 还是 QUICK 模式）。请把 step1 的 QUICK 设为 false 全量重跑。');
end
mu = mean(trainVals);  sd = std(trainVals);
fprintf('归一化(仅train): mu=%.3f dB, sd=%.3f dB\n',mu,sd);

%% ---------- 2) 每个实现内部开滑动窗 ----------
trX=[];trY=[];trL=[];trI=[];
vaX=[];vaY=[];vaL=[];vaI=[];
teX=[];teY=[];teL=[];teI=[];
for k = 1:numel(I)
  c = (I(k).c - mu)/sd;          % 归一化
  n = numel(c);
  for t = W+1:n
    x = c(t-W:t-1);              % 1×W
    switch I(k).split
      case 'train'
        trX=[trX;x]; trY=[trY;c(t)]; trL=[trL;I(k).lid]; trI=[trI;k]; %#ok<AGROW>
      case 'val'
        vaX=[vaX;x]; vaY=[vaY;c(t)]; vaL=[vaL;I(k).lid]; vaI=[vaI;k]; %#ok<AGROW>
      case 'test'
        teX=[teX;x]; teY=[teY;c(t)]; teL=[teL;I(k).lid]; teI=[teI;k]; %#ok<AGROW>
    end
  end
end

%% ---------- 3) 转 GRU cell 格式并保存 ----------
D = struct();
D = fill_set(D,'train',trX,trY,trL,trI,W);
D = fill_set(D,'val',  vaX,vaY,vaL,vaI,W);
D = fill_set(D,'test', teX,teY,teL,teI,W);
D.normMu = mu; D.normSd = sd; D.W = W; D.levels = levels;
% --- 方向自检：序列必须 1×W（行=特征1、列=时间步W） ---
sz=cell2mat(cellfun(@size,D.train.Xcell,'UniformOutput',false));
assert(all(sz(:,1)==1),'Xcell 特征维度必须=1（需要 1×W 行向量）');
fprintf('自检: train Xcell 序列 = 1x%d（特征维度1，正确）\n',sz(1,2));
if ~exist(outDir,'dir'); mkdir(outDir); end
save(fullfile(outDir,'gru_dataset_phys.mat'),'D');

%% ---------- 4) 汇总打印 ----------
fprintf('\n样本数: train=%d val=%d test=%d\n',size(trX,1),size(vaX,1),size(teX,1));
fprintf('test 分档样本数:\n');
for li=1:4
  fprintf('  %-12s %d\n',levels{li},sum(teL==li));
end
fprintf('(每实现开窗 %d 帧 -> 每档 test 5实现 x %d = %d 样本)\n', ...
  64-W, 64-W, 5*(64-W));
if nQuick>0
  warning('发现 %d 个 QUICK 实现已被忽略；请确认 Step1 为全量。',nQuick);
end
disp('Step3 完成，进入 Step4。');
end

function D = fill_set(D,sp,X,y,lid,impId,W)
n = size(X,1);
Xcell = cell(n,1);
for i=1:n
  Xcell{i} = reshape(X(i,:),1,W);   % 强制 1×W（1特征、W个时间步）
end
D.(sp).Xcell = Xcell;
D.(sp).X = X;
D.(sp).y = y;
D.(sp).lid = lid;
D.(sp).imp = impId;
end
