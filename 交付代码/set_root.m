function set_root(newRoot)
% SET_ROOT  检查/打印交付代码当前使用的工程根路径，并统计脚本中残留的绝对路径。
%
%   用法： set_root                    % 只检查
%          set_root('E:\新位置\...')   % 检查新根是否可用于替换（不写入）
%
%   真正替换请用 fix_root_path(新根, true)。

ROOT_OLD = 'D:\ZK-GRU-FSO\stage1\matlab\期刊仿真_物理金标准';

here = fileparts(mfilename('fullpath'));
if nargin < 1 || isempty(newRoot), newRoot = ROOT_OLD; end

fprintf('\n===== 交付代码根路径检查 =====\n');
fprintf('交付包位置      : %s\n', here);
fprintf('工程根（默认）  : %s\n', ROOT_OLD);
fprintf('拟用根路径      : %s\n', newRoot);
fprintf('results 存在    : %d\n', exist(fullfile(newRoot,'results'),'dir') == 7);
fprintf('修改V3\\tables 存在: %d\n', exist(fullfile(newRoot,'修改V3','tables'),'dir') == 7);

mfiles = dir(fullfile(here,'**','*.m'));
nHit = 0; nFile = 0;
for k = 1:numel(mfiles)
  txt = fileread(fullfile(mfiles(k).folder, mfiles(k).name));
  c = numel(strfind(txt, ROOT_OLD));
  if c > 0, nFile = nFile + 1; nHit = nHit + c; end
end
fprintf('\n含旧根路径的 .m 文件 : %d 个，共 %d 处\n', nFile, nHit);
if nHit > 0
  fprintf('若工程已迁移，请执行： fix_root_path(''%s'', true)\n', newRoot);
else
  fprintf('路径已完全相对化/已替换。\n');
end
fprintf('================================\n\n');
end
