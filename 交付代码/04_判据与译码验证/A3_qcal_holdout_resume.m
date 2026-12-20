function A3_qcal_holdout_resume(qP, qM, armName)
% A3_QCAL_HOLDOUT_RESUME  留出半集逐帧增量评估（可断点续跑）
%   每次只跑一个臂，逐帧追加写入 CSV；若中途卡住，重跑同一命令会自动跳过已完成帧。
%
%   用法：
%     A3_qcal_holdout_resume(0.77, 0.69, 'mcs_capped')
%     A3_qcal_holdout_resume(0.77, 0.69, 'pcs')

if nargin < 1 || isempty(qP), qP = 0.77; end
if nargin < 2 || isempty(qM), qM = 0.69; end
if nargin < 3 || isempty(armName), armName = 'mcs_capped'; end

C   = v3_config();
TV4 = v4_pas_table(C.rFEC);
S4  = load(fullfile(C.dataDir,'v3_sigma_step4.mat'));
r   = 5/6;  Rcap = 5.167;
sh  = 5;

mu = S4.muTe + sh;  tr = S4.trueTe + sh;  lid = S4.lidTe;  imp = S4.impTe;
mu = mu(:); tr = tr(:); lid = lid(:); imp = imp(:);
muV = S4.muVa + sh; trV = S4.trueVa + sh; lidV = S4.lidVa;
sV = muV(:) - trV(:);  lidV = lidV(:);

uImp  = unique(imp);
hoImp = uImp(mod(uImp,2)==0);
idxHO = find(ismember(imp, hoImp));
nHO   = numel(idxHO);

if strcmp(armName,'pcs'), q = qP; else, q = qM; end
mLv = zeros(1,4);
for L=1:4, mLv(L) = quantile(sV(lidV==L), max(q,1e-3)); end

csvFile = fullfile(C.outTabV4, sprintf('V3_qcal_ho_%s.csv', armName));

% ---------- 读已完成的帧 ----------
done = [];
if exist(csvFile,'file')
  T = readtable(csvFile);
  done = T.frame;
  fprintf('续跑：已完成 %d/%d 帧\n', numel(done), nHO);
end

fid = fopen(csvFile,'a');
if ~exist(csvFile,'file') || isempty(done)
  fprintf(fid,'arm,q,frame,Rinfo,ok\n');
end

fprintf('臂=%s q=%.2f | 待处理 %d 帧\n', armName, q, nHO - numel(done));

for k = 1:nHO
  t = idxHO(k);
  if ismember(t, done), continue; end
  g = mu(t) - mLv(lid(t));
  Rg = NaN; ok = false;
  if strcmp(armName,'pcs')
    [M,H,~,okp] = pick_act(g, TV4, r);
    if okp
      [ok2, Rr] = pas_dvbs2(M, H, tr(t), r);
      if ~isnan(Rr), ok = ok2; Rg = Rr; end
    end
  else
    [M, mm, Rc] = pick_mcs(g, TV4);
    if M ~= 0
      rs = [1/2 2/3 3/4 4/5 5/6];
      valid = (rs*mm) <= Rc + 1e-9 & (rs*mm) <= Rcap + 1e-9;
      if any(valid)
        rr = max(rs(valid));
        ok = uniform_frame(M, rr, tr(t), 10);
        Rg = rr*mm;
      end
    end
  end
  if isnan(Rg)
    fprintf(fid,'%s,%.2f,%d,NaN,0\n', armName, q, t);
  else
    fprintf(fid,'%s,%.2f,%d,%.6f,%d\n', armName, q, t, Rg, ok);
  end
  if mod(k,25)==0
    fclose(fid); fid = fopen(csvFile,'a');
    fprintf('  进度 %d/%d\n', k, nHO);
  end
end
fclose(fid);

T = readtable(csvFile);
fprintf('\n完成 %d 帧 | 成功 %d (%.1f%%) | 吞吐 %.4f\n', ...
        height(T), sum(T.ok), 100*mean(T.ok), mean(T.Rinfo(T.ok)));
end
