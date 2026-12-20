function C = v3_config()
% V3_CONFIG  【V3 修改版】全文数字的单一事实来源 (single source of truth)
%
%  这一版专门解决"论文正文与代码不一致"的问题：
%  正文第 III-B 节原先写 学习率 1e-3 / 第 50、80 轮衰减到 1/10，
%  而 step4~step10 的实际代码是 学习率 0.01 / 每 40 轮 x0.5 / MiniBatch 128。
%  以下 C.train.* 直接抄自 step4_train_gru.m 与 V2 各脚本，正文必须按这里写。
%
%  用法： C = v3_config();
%  所有脚本只用 C.*，不再出现硬编码路径。

here = fileparts(mfilename('fullpath'));
C.v3Dir  = here;
% ================= 交付版补丁（2026-11-24） =================
% 原写法 C.root = fileparts(here) 假定本文件位于 <工程根>\修改V3\ 下。
% 交付包里本文件位于 <工程根>\交付代码\03_熵表与主闭环\，故显式指定工程根，
% 使 dataDir / outFig / outTab / resDir 仍指向原工程，产出与论文数字一一对应。
% 迁移目录后：运行 fix_root_path('新根') ，或直接改下一行。
C.root   = 'D:\ZK-GRU-FSO\stage1\matlab\期刊仿真_物理金标准';
C.resDir = fullfile(C.root, 'results');
C.dataDir= fullfile(C.root, '修改V3', 'data');
C.outFig = fullfile(C.root, '修改V3', 'figs');
C.outTab = fullfile(C.root, '修改V3', 'tables');
if ~exist(C.outFig,'dir'), mkdir(C.outFig); end
if ~exist(C.outTab,'dir'), mkdir(C.outTab); end
if ~exist(fullfile(C.outFig,'png'),'dir'), mkdir(fullfile(C.outFig,'png')); end
% 口径 V4 的产出单独存放，避免覆盖原表（便于双口径并报）
C.outTabV4 = fullfile(C.root,'修改V3','tables_V4');
if ~exist(C.outTabV4,'dir'), mkdir(C.outTabV4); end
if ~exist(fullfile(C.outFig,'pdf'),'dir'), mkdir(fullfile(C.outFig,'pdf')); end

%% ---------- 原始结果文件（step1~step17 真实产出，勿改） ----------
C.fDS      = fullfile(C.resDir,'step03_数据集','gru_dataset_phys.mat');
C.fGRU     = fullfile(C.resDir,'step04_训练GRU','step4_gru_pred.mat');
C.fBase5   = fullfile(C.resDir,'step05_基线对比');
C.fBase11  = fullfile(C.resDir,'step11_ARKF基线');
C.fClosure = fullfile(C.resDir,'step08b_PCS连续自适应','step8b_pcs.mat');
C.fCSV8b   = fullfile(C.resDir,'step08b_PCS连续自适应','step8b_pcs.csv');
C.fCSV8d   = fullfile(C.resDir,'step08d_k敏感性','step8d_k_sensitivity.csv');
C.fCSV13   = fullfile(C.resDir,'step13_跨档泛化','step13_generalization.csv');
C.fCSV17   = fullfile(C.resDir,'step17_门限物理验证','step17_gmi_threshold.csv');
C.fFam     = fullfile(C.dataDir,'step10_preds.mat');     % Pall(1080,4,5)
C.fAbl     = fullfile(C.dataDir,'step6_ablation_v2.mat');% 12 组 L x H
C.fWin     = fullfile(C.dataDir,'step7_window_v2.mat');  % W 消融

%% ---------- 训练超参（= step4_train_gru.m 实际值，正文以此为准） ----------
C.train.L          = 2;
C.train.H          = 8;
C.train.params     = 657;
C.train.bytes      = 2.57;        % KB, 657*4/1024
C.train.W          = 10;          % 输入窗长
C.train.nSeed      = 5;
C.train.EPOCHS     = 100;
C.train.BATCH      = 128;
C.train.LR0        = 0.01;        % ★ 正文原写 1e-3，错
C.train.DropPeriod = 40;          % ★ 正文原写 50/80 两段，错
C.train.DropFactor = 0.5;         % ★ 正文原写 1/10，错
C.train.optimizer  = 'adam';
C.train.noEarlyStop= true;        % 未启用早停（与正文一致）

%% ---------- 链路 / PCS 参数（与 step8b、step8d 一致） ----------
C.m        = 8;                   % 复符号最大比特（256-QAM）
C.eta0     = 0.92;                % 原稿"经验折算"值；实测值由 v3_f02 给出
C.rFEC     = 5/6;                 % ← step8b 里编程写成 1/1.2，数值相同，口径统一为 5/6
C.hMin0    = 0.5;                 % 原稿假定值（见 v3_f02：MB-QAM 下需复核）
C.margin   = 0.5;                 % 固定裕量 dB
C.fixedSnr = 8;                   % Fixed 策略假定 SNR
C.snrHard  = -10;                 % 接收机失锁门限 dB
C.kDefault = 3;                   % 正文默认退避系数 k

% --- 标称 SNR 尺度（2026-11-24 决定抬到 30 dB）---
% 15 -> 30：整条 SNR 曲线精确平移 +15 dB，z-score 不变，已训练网络可原样复用。
% 置 0 可回到原 15 dB 尺度做对照。
C.snrShiftDB = 15;                 % 标称 SNR 抬升量（dB）

%% ---------- 统一配色（与期刊图集一致：柔和、无灰无棕） ----------
P.blue   = [0.235 0.329 0.533];
P.sky    = [0.302 0.733 0.835];
P.green  = [0.000 0.627 0.529];
P.orange = [0.953 0.608 0.498];
P.red    = [0.902 0.294 0.208];
P.dred   = [0.702 0.157 0.157];
P.khaki  = [0.690 0.612 0.522];
P.purple = [0.494 0.400 0.698];
P.teal   = [0.180 0.560 0.520];
P.ink    = [0.15 0.15 0.15];
P.grey   = [0.55 0.55 0.55];
C.P = P;
C.lw = 1.6;                       % 统一线宽

C.levels     = {'weak','moderate','strong','very strong'};
C.levelKeys  = {'weak','moderate','strong','very_strong'};
C.levelCols  = [P.sky; P.green; P.orange; P.red];
C.methods    = {'Fixed','Persistence','GRU','GRU-BO','Genie'};
end
