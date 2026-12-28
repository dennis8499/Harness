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
      if(name==='workflow' && ['audit','replay'].includes(args[0])) {
        try {
          const r=JSON.parse(stdout);
          const code=err ? err.code : 0;
          const valid={PASS:0,PASS_WITH_EXCLUSIONS:0,FAIL:1,UNVERIFIED:2,WAITING_DECISION:3};
          if(err?.killed || r.work!==args[1] || !Object.hasOwn(valid,r.verdict) ||
              valid[r.verdict]!==code || r.state!==r.verdict) throw Error();
          if(args[0]==='audit' && (r.schema!==8 || r.phases?.length!==11 ||
              !Array.isArray(r.exclusions) || (code===0 && (r.exclusions.length>0)!==(r.verdict==='PASS_WITH_EXCLUSIONS')) ||
              (code===0 && r.phases.some(p=>p.state!=='PASS')))) throw Error();
          if(args[0]==='replay' && (!r.full || r.phase!==args[3] || !r.proof)) throw Error();
          return resolve(r);
        } catch { return reject(Error('無法核對此工作的查驗或重跑結果，請查看 Harness 輸出。')); }
      }
      if (name==='workflow' && ['gate','lint','guard'].includes(args[0])) {
        const code=err ? err.code : 0;
        try {
          const r=JSON.parse(stdout);
          if (r.work!==args[1] || !Number.isInteger(code) || err?.killed) throw Error();
          if (args[0]==='gate') {
            const excluded = r.exclusions ?? [];
            if (!Array.isArray(excluded) || excluded.some(item=>!item?.case || !item.check ||
                !['human','ui','external'].includes(item.category) || !item.reason?.trim()) ||
                new Set(excluded.map(item=>item.case)).size!==excluded.length) throw Error();
            const partial=code===0 && excluded.length>0;
            if (partial && r.message!=='可驗證範圍通過，另有 '+excluded.length+' 項未驗證') throw Error();
            if (r.schema!==1 || args[2]!=='--target' || r.target!==args[3] || code!==r.exit_code ||
              !['plan','verify','accept','complete'].includes(r.target) || code<0 || code>3 ||
              r.verdict!==(partial?'PASS_WITH_EXCLUSIONS':['PASS','FAIL','UNVERIFIED','WAITING_DECISION'][code]) ||
              !r.phase || !r.state || !('subject' in r) || !('revision' in r) || !('next' in r) ||
              !Array.isArray(r.reasons) || Boolean(code)!==Boolean(r.reasons.length) ||
              (code===0 && !/^[a-f0-9]{64}$/.test(r.revision))) throw Error();
          } else if (args[0]==='lint') {
            if ({PASS:0,FAIL:1,UNVERIFIED:2,NEEDS_REVIEW:2}[r.state]!==code ||
              !Array.isArray(r.diagnostics) || (code===0 && r.diagnostics.length)) throw Error();
          } else if (code!==0 || !['READY','UNCHANGED','PREVIEW','UPDATED'].includes(r.state) ||
                     !Array.isArray(r.matches) || !Array.isArray(r.gaps) || !Array.isArray(r.changes)) throw Error();
          return resolve(r);
        } catch {
          return reject(Error('無法確認 Harness 回應或結束碼，請查看輸出並確認工作階段。'));
        }
      }
      const diagnostic=['review-check','glossary','explore','follow-up','resolve'].includes(args[0]) || args[0]==='trace' || args[0]==='summary' || (args[0]==='status' && ['--brief','--explain'].includes(args[2])) ||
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
        let failure = (stderr || stdout || err.message).trim().slice(-800);
        if (name === 'workflow' && args[0] === 'preflight' && !stderr) {
          try {
            const report = JSON.parse(stdout);
            const reasons = [
              ...(report.probes || []).filter(p => p.level === 'BLOCKED').map(p => p.check + '　' + p.detail),
              ...(report.architecture || []).filter(p => p.status !== 'PASS').map(p => p.id + '　' + p.detail),
            ];
            if (reasons.length) failure = reasons.join('\n').slice(0,800);
          } catch { /* Keep the original message for non-JSON failures. */ }
        }
        const msg = err.code === 'ENOENT' ? '找不到 Python，請設定 harness.pythonPath。' : failure;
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
