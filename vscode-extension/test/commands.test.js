'use strict';
// Simulated VS Code dialog choices, real files, installer, Python bootstrap and model engines.
const test = require('node:test');
const assert = require('node:assert/strict');
const path = require('node:path');
const os = require('node:os');
const fs = require('node:fs/promises');
const vm = require('node:vm');

test('specification command: cancel, run, retain historical work and fail closed at preflight',
     {timeout:600000},async t=>{
  const root = await fs.mkdtemp(path.join(os.tmpdir(),'Harness commands '));
  t.after(async()=>{
    const dir = await fs.realpath(root);
    assert.equal(path.dirname(dir),await fs.realpath(os.tmpdir()));
    assert.ok(path.basename(dir).startsWith('Harness commands '));
    await fs.rm(dir,{recursive:true,force:true});
  });
  const base = process.env.HARNESS_INSTALLED || path.resolve(__dirname,'..');
  const ext = process.env.HARNESS_INSTALLED || path.resolve(__dirname,'../..');
  const handlers = new Map();
  const logs=[],errors=[],previews=[];
  let confirm;
  const vscode={
    window:{createOutputChannel:()=>({show(){},appendLine:s=>logs.push(s)}),
      registerTreeDataProvider:()=>({}), showWarningMessage:async()=>confirm,
      showErrorMessage:s=>errors.push(s), showInformationMessage:()=>{},
      showTextDocument:async()=>{}, withProgress:async(_,cb)=>cb()},
    workspace:{isTrusted:true,workspaceFolders:[{uri:{fsPath:root}}],getConfiguration:()=>({get:()=>''})},
    commands:{registerCommand:(name,cb)=>handlers.set(name,cb),
      executeCommand:async(name,uri)=>previews.push([name,uri])},
    EventEmitter:class {fire(){}}, ProgressLocation:{Notification:1},Uri:{file:f=>f}
  };
  const scope={module:{exports:{}},process,require:n=>n==='vscode'?vscode:
    n==='./runner'?require(path.join(base,'runner.js')):require(n)};
  vm.runInNewContext(await fs.readFile(path.join(base,'extension.js'),'utf8'),scope);
  scope.module.exports.activate({subscriptions:[],extensionPath:ext});
  const cmd=(name,id)=>handlers.get('harness.'+name)(id?{root,id}:undefined);
  const legacy=path.join(root,'docs','specs','legacy');
  await fs.mkdir(path.join(legacy,'verification'),{recursive:true});
  await fs.writeFile(path.join(legacy,'development-spec.md'),'old');
  await fs.writeFile(path.join(legacy,'verification','ledger.json'),'{}');
  assert.equal((await cmd('install'))?.action,'install',errors.join(' '));
  assert.equal(await cmd('example'),'transfer-demo');
  const work=path.join(root,'docs','specs','transfer-demo');
  await cmd('verify');
  assert.equal(previews.length,0);
  await assert.rejects(fs.access(path.join(root,'.verify-requirements','.venv')));
  confirm='執行';
  await cmd('verify','legacy');
  assert.equal(errors.length,1);
  assert.equal(await fs.readFile(path.join(legacy,'development-spec.md'),'utf8'),'old');
  assert.equal((await cmd('verify'))?.state,'PENDING',errors.join(' ')+' '+logs.slice(-2).join(' '));
  assert.equal(previews.length,1);
  assert.equal(previews[0][0],'markdown.showPreview');
  const results=path.join(work,'verification','results.json');
  const raw=await fs.readFile(results,'utf8');
  assert.equal(JSON.parse(raw).status,'VERIFIED');
  assert.equal(JSON.parse(raw).checks.filter(r=>r.engine==='mutation'&&r.status==='PASS').length,4);
  const data=JSON.parse(await fs.readFile(path.join(work,'scenarios.json'),'utf8'));
  assert.equal(data.scenarios.length,5);
  assert.equal(data.revision,(await cmd('status')).revision);
  assert.match(await fs.readFile(path.join(work,'scenarios.feature'),'utf8'),/@CASE-05/);
  await cmd('scenarios');
  await cmd('feature');
  assert.equal(errors.length,1);
  confirm=undefined;
  assert.equal(await cmd('baseline'),undefined);
  confirm='執行';
  assert.equal((await cmd('baseline')).state,'MEASURED');
  await fs.writeFile(path.join(work,'progress.jsonl'),'incomplete\n');
  await cmd('verify');
  assert.equal(errors.length,2);
  assert.equal(await fs.readFile(results,'utf8'),raw);
});
