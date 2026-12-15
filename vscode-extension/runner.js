'use strict';
const {execFile} = require('node:child_process');
const path = require('node:path');

function workId(value) {
  if (typeof value !== 'string' || !/^[\p{L}\p{N}_][\p{L}\p{N}_.-]{0,79}$/u.test(value) ||
      value.endsWith('.') || /^(con|prn|aux|nul|com[1-9]|lpt[1-9])(\.|$)/i.test(value))
    throw Error('請使用 1 至 80 個字母、數字、底線、連字號或點，首字須為文字、數字或底線。');
  return value;
}

function run(python, root, scripts, name, args, log) {
  const cmd = ['-I','-B','-X','utf8',path.join(scripts, name + '.py'), ...args];
  return new Promise((resolve, reject) => {
    const proc = execFile(python, cmd, {cwd:root, windowsHide:true, shell:false,
      encoding:'utf8', timeout:900000, maxBuffer:4*1024*1024}, (err, stdout, stderr) => {
      if (stdout) log(stdout.trim());
      if (stderr) log(stderr.trim());
      if (err && (name !== 'bootstrap' || ![1,2,3].includes(err.code) ||
          !/^(FAILED|UNVERIFIED|WAITING_DECISION) [0-9a-f]{64}\r?$/m.test(stdout))) {
        const msg = err.code === 'ENOENT' ? '找不到 Python，請設定 harness.pythonPath。' :
          (stderr || stdout || err.message).trim().slice(-800);
        return reject(new Error(msg));
      }
      if (name === 'bootstrap') return resolve(stdout);
      try { resolve(JSON.parse(stdout)); } catch { reject(Error('無法解析執行結果，請查看 Harness 輸出。')); }
    });
    proc.stdin.end();
  });
}
module.exports = {workId,run};
