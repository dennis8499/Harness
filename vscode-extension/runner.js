'use strict';
const {execFile} = require('node:child_process');
const path = require('node:path');

function workId(value) {
  if (typeof value !== 'string' || !/^[\p{L}\p{N}_][\p{L}\p{N}_.-]{0,79}$/u.test(value) ||
      value.endsWith('.') || /^(con|prn|aux|nul|(?:com|lpt)[1-9¹²³])(\.|$)/i.test(value))
    throw Error('請使用 1 至 80 個字母、數字、底線、連字號或點，首字須為文字、數字或底線。');
  return value;
}

function run(python, root, scripts, name, args, log, input='') {
  const cmd = ['-I','-B','-X','utf8',path.join(scripts, name + '.py'), ...args];
  return new Promise((resolve, reject) => {
    const proc = execFile(python, cmd, {cwd:root, windowsHide:true, shell:false,
      encoding:'utf8', timeout:900000, maxBuffer:4*1024*1024}, (err, stdout, stderr) => {
      if (stdout && args[0]!=='preview') log(stdout.trim());
      const diagnostic=['glossary','explore','follow-up','resolve'].includes(args[0]) || args[0]==='trace' || args[0]==='summary' || (args[0]==='status' && ['--brief','--explain'].includes(args[2])) ||
        (args[0]==='preflight' && args[2]==='--environment');
      if (name==='workflow' && diagnostic && [1,2].includes(err?.code)) {
        try {
          const report=JSON.parse(stdout);
          if (['BLOCKED','FAIL','FAILED'].includes(report.state) &&
              (args[0]==='preflight' ? Array.isArray(report.probes) : report.work===args[1])) return resolve(report);
        } catch { /* Keep malformed responses on the normal error path. */ }
      }
      if (err?.code===2 && name==='workflow' && ['status','plan','replan'].includes(args[0])) {
        try {
          const report=JSON.parse(stdout);
          if (report.state==='BLOCKED' && (report.revision || report.proposal) && report.blockers) return resolve(report);
        } catch { /* Follow the normal error path. */ }
      }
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
    proc.stdin.on('error',error=>{if (error.code!=='EPIPE') reject(error);});
    proc.stdin.end(input,'utf8');
  });
}
module.exports = {workId,run};
