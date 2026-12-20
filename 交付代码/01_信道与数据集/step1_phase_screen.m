function step1_phase_screen()
% =========================================================================
% 【期刊仿真 物理金标准 · Step1】物理信道
% 带状相位屏 + Taylor冻结流 + 孔径面SMF-28耦合 -> SNR
% 对应大论文硬件：HOLOEYE PLUTO-TELCO(1080x1920,8um)、准直器D=10mm、
%   外尺度L0=10m、内尺度l0=0.1mm、波长1550nm、SMF-28e+(MFD~10.4um)
% 修正会议代码 fenzuATpicture 五大硬伤：
%   1) 每实现独立带状屏(非单屏circshift、无环绕、无伪重复)
%   2) 风速标定：每相干时间tauy内采4点 -> 信道有真实动力学
%   3) 加回Frehlich次谐波(大尺度)
%   4) 去掉 +pi 显示hack
%   5) 接收口径=准直器10mm(非8cm)
% 全量：4档 x 25实现(train16/val4/test5)，约10-20分钟。
% =========================================================================
% #######################################################################
% 【数据版本说明（2026-12-17 核对）】
%   本脚本当前默认 nTrain/nVal/nTest = 30/10/10（4 档 x 50 实现，共 200 个
%   *_imp*.mat），对应 results\step01_物理信道 下的 50 实现输出；这属于
%   后续的扩展/历史重跑，**不是稿件使用的数据集**。
%   稿件最终数据集 = 4 档 x 25 实现、按 train16/val4/test5 划分（100 个实现），
%   由 step1_phase_screen_backup.m 生成，归档在
%   results\step01_物理信道_25实现_backup，并拷贝在
%   交付代码\07_数据与结果\01_信道mat。
%   该 25 实现版本的相位屏 240 Hz 细网格强度 SI（= var(Ifine)/mean(Ifine)^2）：
%     weak/moderate/strong/very_strong = 0.00951 / 0.40848 / 1.15032 / 1.86638
%   注意：稿件表 1 的 Dataset-SI 行不是这个 240 Hz 口径，而是测试集帧级
%   等效 SNR 的 SI，由 修改V3\tbl1_stats.m 计算（Table1_stats_recomputed.csv）：
%     0.00783 / 0.34336 / 1.12247 / 1.52698（= 表中 0.01/0.34/1.12/1.53）。
%   两者采样率与统计集合不同，不能互换。
% #######################################################################
clear; clc; close all;
QUICK = false;                % true=每档2实现快速验证；false=train16/val4/test5
EXPORT_PNG = true;           % 是否导出SLM播放图(仿真阶段关闭、硬件阶段再开)

%% ---------------- 路径（自包含） ----------------
root = 'D:\ZK-GRU-FSO\stage1\matlab\期刊仿真_物理金标准\results\step01_物理信道';
slmRoot = fullfile(root,'SLM播放图');
if ~exist(root,'dir'); mkdir(root); end

%% ---------------- 物理/网格参数（大论文） ----------------
lambda = 1550e-9;             % 波长 [m]
L0 = 10;                      % 外尺度 [m]
l0 = 1e-4;                    % 内尺度 [m]=0.1mm
Dap = 0.010;                  % 准直器/接收有效口径 [m]=10mm
wIn = 3.8e-3;                 % SLM上入射高斯光束半径 [m](直径7.6mm<SLM短边8.64)
wFib = 10.4e-6/2;             % SMF-28模场半径 [m]=5.2um
fLens = pi*wIn*wFib/lambda;   % 接收透镜焦距~40mm(焦斑匹配光纤MFD,最佳耦合)

Ny = 512;                     % 仿真网格(方形窗)
Lwin = 12e-3;                 % 物理窗 12mm
delta = Lwin/Ny;              % 网格间距 ≈23.4um(<l0/2=50um,可分辨内尺度)

framesC = 64;                 % 每实现 coarse 帧数
nPer = 4;                     % 每coarse块 fine 点数
framesF = framesC*nPer;       % fine 帧=256
dtC = 16.67e-3;               % coarse 帧间隔 60Hz
dtF = dtC/nPer;               % fine 帧间隔 ≈4.17ms(240Hz)

nTrain=30; nVal=10; nTest=10;
nImp = 2; if ~QUICK; nImp=nTrain+nVal+nTest; end   % 25

%% ---------------- 四档湍流 ----------------
cfg = struct( ...
  'name',{'weak','moderate','strong','very_strong'}, ...
  'r0',{0.020,0.005,0.002,0.001}, ...
  'meanSNR',{15,15,15,15}, ...
  'tauy',{0.040,0.025,0.020,0.017});

% 坐标(一个方形窗)
ax = (-Ny/2:Ny/2-1)*delta;
[Xg,Yg] = meshgrid(ax,ax);
Ein = exp(-(Xg.^2+Yg.^2)/wIn^2);          % SLM面入射场(振幅)

%% ---------------- 主循环 ----------------
R = struct([]);
for ci = 1:4
  r0 = cfg(ci).r0;  tauy = cfg(ci).tauy;  meanSNR = cfg(ci).meanSNR;
  v = r0/tauy;                         % 等效风速：使相干时间=tauy
  shiftPx = v*dtF/delta;               % 每fine帧沿风位移(像素)
  Nx = Ny + ceil(framesF*shiftPx) + Ny;% 带状屏长度(沿风)
  Nx = Nx + mod(Nx,2);                 % 强制偶数(频率网格对称)
  if ~exist(fullfile(slmRoot,cfg(ci).name),'dir')
    mkdir(fullfile(slmRoot,cfg(ci).name)); end
  snrFloor = -15;                      % 接收机噪底/测量动态范围下限(dB,硬件用实测噪底标定)
  epsN = 10^((snrFloor-meanSNR)/10);   % 数值底噪: I->0 时 SNR->snrFloor(不再人为钉2dB)

  allIfine = []; allIcoarse=[];
  for imp = 1:nImp
    rng(20261008 + 1000*ci + imp);     % 每实现独立、可复现
    band = ft_sh_band(r0,Ny,Nx,delta,L0,l0);   % 独立带状相位屏
    Ifine = zeros(framesF,1);
    for f = 1:framesF
      x0 = round((f-1)*shiftPx)+1;
      win = band(:, x0:x0+Ny-1);       % Taylor窗口平移(连续、无环绕)
      E1 = Ein .* exp(1i*win);
      Ifine(f) = couple_ap(E1,Ein);    % 孔径面SMF耦合效率(静态=1)
    end
    % 功率域块平均 -> coarse
    Icoarse = mean(reshape(Ifine,nPer,framesC),1)';
    snrCoarse = meanSNR + 10*log10(Icoarse+epsN);
    snrFine = meanSNR + 10*log10(Ifine+epsN);
    allIfine = [allIfine; Ifine];      %#ok<AGROW>
    allIcoarse = [allIcoarse; Icoarse];%#ok<AGROW>
    % SLM播放图(coarse帧 -> 1080x1920)；仿真阶段关闭，硬件阶段对选定档再导出
    if EXPORT_PNG
      pick = round(linspace(2,framesF-2,framesC));
      for t = 1:framesC
        win = band(:, round((pick(t)-1)*shiftPx)+(1:Ny));
        bb = mod(win,2*pi)/(2*pi);
        slm = imresize(bb,[1080 1920],'bilinear');
        fn = fullfile(slmRoot,cfg(ci).name,sprintf('imp%02d_pic%03d.png',imp,t));
        imwrite(slm,fn);
      end
    end
    % 划分标签 + 存数据
    if QUICK
      split='quick';
    else
      if imp<=nTrain; split='train'; elseif imp<=nTrain+nVal; split='val'; else split='test'; end
    end
    save(fullfile(root,sprintf('%s_imp%02d.mat',cfg(ci).name,imp)), ...
      'Ifine','Icoarse','snrFine','snrCoarse','r0','v','shiftPx','split','lambda');
  end

  %% ---------------- 标定该档 ----------------
  SI = var(allIfine)/mean(allIfine)^2;
  tauEmp = acf_tau(allIfine,dtF);
  thrSNR = 3;                               % 深衰/中断固定门限=最低MCS(3dB)
  thrI = 10^((thrSNR-meanSNR)/10)-epsN;     % 对应功率门限
  deep = allIfine<thrI;
  fadeDur = mean_run(deep,dtF);
  outagePct = 100*mean(deep);
  R(ci).name=cfg(ci).name; R(ci).r0=r0; R(ci).v=v; R(ci).shiftPx=shiftPx;
  R(ci).SI=SI; R(ci).tauEmp=tauEmp; R(ci).fadeMs=fadeDur*1000;
  R(ci).outagePct=outagePct;
  R(ci).meanSNR=mean(allIcoarse);
end

%% ---------------- 汇总表 ----------------
T = table(string({R.name})',[R.r0]',[R.v]',[R.shiftPx]',[R.SI]', ...
  [R.tauEmp]'*1000,[R.fadeMs]',[R.outagePct]', ...
  'VariableNames',{'level','r0_m','v_ms','shiftPx_fine','SI','tau_ms','fadeDur_ms','outagePct'});
disp(T);
writetable(T,fullfile(root,'相位屏标定汇总.csv'));
save(fullfile(root,'phase_summary.mat'),'R');
disp('Step1 完成。');
end

% =========================================================================
% 局部函数
% =========================================================================
function phz = ft_sh_band(r0,Ny,Nx,delta,L0,l0)
% 矩形带状相位屏：沿风(x)长Nx、横向(y)Ny；FFT高频 + 三级次谐波(带状连续)
fm = 5.92/l0/(2*pi); f0=1/L0;
% --- 高频 FFT(矩形) ---
dfx=1/(Nx*delta); dfy=1/(Ny*delta);
fx=(-Nx/2:Nx/2-1)*dfx; fy=(-Ny/2:Ny/2-1)*dfy;
[FX,FY]=meshgrid(fx,fy); [~,F]=cart2pol(FX,FY);
PSD=0.023*r0^(-5/3)*exp(-(F/fm).^2)./(F.^2+f0^2).^(11/6);
df=1/(Ny*delta);                 % 高频FFT频率下限=1/D,与次谐波(≤df/3)衔接
PSD(F<df)=0;                     % 径向低频交次谐波,避免带状沿风更小dfx重复计数
cn=(randn(Ny,Nx)+1i*randn(Ny,Nx)).*sqrt(PSD)*sqrt(dfx*dfy);
phzHi=real(ifftshift(ifft2(ifftshift(cn)))*(Nx*Ny));  % Schmidt约定:cn已含df,缩放Nx*Ny
% --- 次谐波(在带状坐标连续，随Taylor平移自然连续) ---
D=Ny*delta;
x=(-Nx/2:Nx/2-1)*delta; y=(-Ny/2:Ny/2-1)*delta;
[X,Y]=meshgrid(x,y); phzLo=zeros(Ny,Nx);
for p=1:3
  delf=1/(3^p*D); gs=(-1:1)*delf;
  [GX,GY]=meshgrid(gs,gs); [~,f]=cart2pol(GX,GY);
  PS=0.023*r0^(-5/3)*exp(-(f/fm).^2)./(f.^2+f0^2).^(11/6); PS(2,2)=0;
  cns=(randn(3)+1i*randn(3)).*sqrt(PS)*delf;
  for ii=1:9
    arg=2*pi*(GX(ii)*X+GY(ii)*Y);
    phzLo=phzLo+real(cns(ii))*cos(arg)-imag(cns(ii))*sin(arg);
  end
end
phz=phzHi+(phzLo-mean(phzLo(:)));
end

function eta = couple_ap(E1,W)
% 单模光纤耦合效率：在接收孔径平面，与光纤反向准直的高斯模式 W(=Ein,收发匹配)重叠积分
num = abs(sum(E1.*conj(W),'all'))^2;
den = sum(abs(E1).^2,'all')*sum(abs(W).^2,'all');
eta = num/den;
end

function tau = acf_tau(x,dt)
% 由自相关函数 1/e 估计相干时间
x=x(:); x=x-mean(x);
ac=xcorr(x,'normalized'); ac=ac(length(x):end);
idx=find(ac<exp(-1),1);
if isempty(idx); tau=dt*length(x); else tau=dt*idx; end
end

function mrun = mean_run(flag,dt)
% 连续为真的平均持续时长
d=diff([0;flag(:);0]);
st=find(d==1); en=find(d==-1);
if isempty(st); mrun=0; else mrun=mean(en-st)*dt; end
end
