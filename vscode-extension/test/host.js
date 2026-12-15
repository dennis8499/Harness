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
    assert.equal(state.commands,12);
    const call=(op)=>vs.commands.executeCommand('harness.'+op);
    const installed=await call('install');
    assert.equal(installed?.action,'install');
    state.install=installed.action;
    assert.equal(await call('example'),'transfer-demo');
    assert.equal((await call('status'))?.phase,'specification');
    const scripts=path.join(installed.destination,'scripts');
    const run=async(file,...args)=>(await promisify(execFile)(process.env.HARNESS_PYTHON,
      ['-I','-B','-X','utf8',path.join(scripts,file),...args],{cwd:root,windowsHide:true,timeout:300000})).stdout;
    const work='docs/specs/transfer-demo';
    assert.match(await run('verify.py',work),/^VERIFIED /);
    const results=JSON.parse(await fs.readFile(path.join(root,work,'verification/results.json'),'utf8'));
    state.engines=results.checks.map(r=>r.engine+' '+r.status);
    assert.equal(JSON.parse(await run('workflow.py','plan','transfer-demo')).state,'PENDING');
    state.plan=(await call('status'))?.state;
    assert.equal(state.plan,'PENDING');
    assert.match(await fs.readFile(path.join(root,work,'PLAN.md'),'utf8'),/兩倉調撥/);
    assert.equal(results.checks.filter(c=>c.engine==='mutation'&&c.status==='PASS').length,4);
    await call('scenarios');
    await call('feature');
    state.scenarios=JSON.parse(await fs.readFile(path.join(root,work,'scenarios.json'),'utf8')).scenarios.length;
    assert.equal(state.scenarios,5);
    assert.match(await fs.readFile(path.join(root,work,'scenarios.feature'),'utf8'),/@CASE-04/);
    await call('plan');
    state.ok=true;
  } catch(error) { state.error=error.stack; throw error; }
  finally { await fs.writeFile(receipt,JSON.stringify(state,null,2)); }
};
