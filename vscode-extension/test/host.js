'use strict';
// Loaded by the real VS Code extension host, using a disposable profile and workspace.
const assert=require('node:assert/strict');
const path=require('node:path');
const fs=require('node:fs/promises');
const {execFile}=require('node:child_process');
const {promisify}=require('node:util');
const vs=require('vscode');
exports.run=async()=>{
  const root=vs.workspace.workspaceFolders[0].uri.fsPath;
  const receipt=process.env.HARNESS_RECEIPT;
  const state={};
  try {
    const ext=vs.extensions.getExtension('local-harness.harness-workflow');
    assert.ok(ext);
    await ext.activate();
    state.vscode=vs.version;
    state.extension=ext.packageJSON.version;
    state.trusted=vs.workspace.isTrusted;
    assert.equal(await fs.realpath(ext.extensionPath),await fs.realpath(process.env.HARNESS_EXTENSION));
    const registered=await vs.commands.getCommands(true);
    state.commands=ext.packageJSON.contributes.commands.filter(c=>registered.includes(c.command)).length;
    assert.equal(state.commands,ext.packageJSON.contributes.commands.length);
    assert.ok(registered.includes('harness.authorize'));
    assert.ok(registered.includes('harness.replan'));
    const call=(op)=>vs.commands.executeCommand('harness.'+op);
    const installed=await call('install');
    assert.equal(installed?.action,'install');
    state.install=installed.action;
    assert.equal(await call('example'),'transfer-demo');
    assert.equal((await call('explore')).candidates[0].kind,'transfer');
    assert.equal((await call('followUp')).file,'FOLLOW-UP.md');
    assert.equal((await call('decisions')).decisions.length,0);
    assert.equal((await call('preflight')).state,'READY');
    assert.equal((await call('summary')).state,'UNVERIFIED');
    assert.equal((await call('status'))?.phase,'specification');
    const scripts=path.join(installed.destination,'scripts');
    const run=async(file,...args)=>(await promisify(execFile)(process.env.HARNESS_PYTHON,
      ['-I','-B','-X','utf8',path.join(scripts,file),...args],{cwd:root,windowsHide:true,timeout:300000})).stdout;
    const work='docs/specs/transfer-demo';
    assert.match(await run('verify.py',work),/^VERIFIED /);
    const results=JSON.parse(await fs.readFile(path.join(root,work,'verification/results.json'),'utf8'));
    state.engines=results.checks.map(r=>r.engine+' '+r.status);
    assert.equal(JSON.parse(await run('workflow.py','plan','transfer-demo')).state,'PENDING');
    const draft=await call('status');
    assert.equal(draft.target,'plan');
    assert.equal(draft.can_begin,false);
    state.plan=draft.state;
    assert.equal(state.plan,'PENDING');
    state.delivery=(await call('summary')).state;
    assert.equal(state.delivery,'DRAFT');
    assert.deepEqual((await call('explain')).changed_inputs,[]);
    assert.equal((await call('revisionTemplate')).base,draft.revision);
    const template=await call('reviewTemplate');
    assert.equal(template.subject,draft.revision);
    assert.equal(template.verdict,undefined);
    state.checklist=Object.keys(template.checklist).length;
    assert.equal(state.checklist,30);
    assert.match(await fs.readFile(path.join(root,work,'PLAN.md'),'utf8'),/兩倉調撥/);
    assert.equal(results.checks.filter(c=>c.engine==='mutation'&&c.status==='PASS').length,4);
    assert.deepEqual((await call('trace')).metrics.evidence,[0,3]);
    await call('scenarios');
    await call('feature');
    state.scenarios=JSON.parse(await fs.readFile(path.join(root,work,'scenarios.json'),'utf8')).scenarios.length;
    assert.equal(state.scenarios,5);
    assert.match(await fs.readFile(path.join(root,work,'scenarios.feature'),'utf8'),/@CASE-04/);
    await call('plan');
    assert.equal(await call('member'),'member-demo');
    const member='docs/specs/member-demo';
    const measured=JSON.parse(await run('workflow.py','baseline','member-demo'));
    assert.equal(measured.observations.member.count,3);
    assert.match(await run('verify.py',member),/^VERIFIED /);
    const result=JSON.parse(await run('workflow.py','plan','member-demo'));
    assert.equal(result.state,'PENDING');
    assert.deepEqual(result.contracts,{'FE-1':'PASS','BE-1':'PASS','DB-1':'PASS'});
    state.contracts=result.contracts;
    for (const [op,file] of Object.entries({frontend:'FRONTEND.md',backend:'BACKEND.md',database:'DB-TABLES.md'})) {
      await vs.commands.executeCommand('harness.'+op,{root,id:'member-demo'});
      const body=await fs.readFile(path.join(root,member,file),'utf8');
      assert.ok(body.includes(result.revision) && body.includes('CASE-04'));
    }
    state.memberCases=JSON.parse(await fs.readFile(path.join(root,member,'scenarios.json'),'utf8')).scenarios.length;
    assert.equal(state.memberCases,19);
    state.ok=true;
  } catch(error) { state.error=error.stack; throw error; }
  finally { await fs.writeFile(receipt,JSON.stringify(state,null,2)); }
};
