function fix_root_path(newRoot, doWrite)
% FIX_ROOT_PATH  把交付代码里所有 .m/.py 的旧绝对根路径替换为新根路径。
%
%   用法： fix_root_path('E:\新位置\期刊仿真_物理金标准')        % 预演，不写入
%          fix_root_path('E:\新位置\期刊仿真_物理金标准', true)   % 真正写入（先备份 .bak_root）
%
%   注意：v3_config.m 里也有一处显式根路径，同样会被替换。

if nargin < 1 || isempty(newRoot)
  error('用法：fix_root_path(新根路径 [, true])');
end
if nargin < 2, doWrite = false; end

ROOT_OLD = 'D:\ZK-GRU-FSO\stage1\matlab\期刊仿真_物理金标准';
here = fileparts(mfilename('fullpath'));

if ~exist(newRoot,'dir')
  error('新根路径不存在：%s', newRoot);
end

files = [dir(fullfile(here,'**','*.m')); dir(fullfile(here,'**','*.py'))];
nFile = 0; nHit = 0;
for k = 1:numel(files)
  f = fullfile(files(k).folder, files(k).name);
  txt = fileread(f);
  c = numel(strfind(txt, ROOT_OLD));
  if c == 0, continue; end
  nFile = nFile + 1; nHit = nHit + c;
  if doWrite
    copyfile(f, [f '.bak_root']);
    fid = fopen(f,'w','n','UTF-8');
    fwrite(fid, strrep(txt, ROOT_OLD, newRoot));
    fclose(fid);
  end
end

if doWrite
  fprintf('已替换 %d 个文件、%d 处路径 -> %s\n', nFile, nHit, newRoot);
  fprintf('原文件备份为 *.bak_root，确认无误后可删除。\n');
else
  fprintf('[预演] 将替换 %d 个文件、%d 处路径 -> %s\n', nFile, nHit, newRoot);
  fprintf('加第二参数 true 才会真正写入。\n');
end
end
