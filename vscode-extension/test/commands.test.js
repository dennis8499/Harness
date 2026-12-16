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
  const scope={module:{exports:{}},process,__dirname:base,require:n=>n==='vscode'?vscode:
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
  assert.equal(await cmd('member'),'member-demo');
  assert.equal((await cmd('baseline','member-demo')).observations.member.count,3);
  const report=await cmd('verify','member-demo');
  assert.equal(report?.state,'PENDING',errors.join(' '));
  assert.deepEqual(report.contracts,{'FE-1':'PASS','BE-1':'PASS','DB-1':'PASS'});
  for(const key of ['frontend','backend','database']) await cmd(key,'member-demo');
  assert.deepEqual(previews.slice(-3).map(p=>path.basename(p[1])),['FRONTEND.md','BACKEND.md','DB-TABLES.md']);
  assert.equal(errors.length,2);
  await cmd('frontend','transfer-demo');
  assert.equal(errors.length,3);
  const member=path.join(root,'docs/specs/member-demo');
  const ledger=path.join(member,'verification/ledger.json');
  const bad=JSON.parse(await fs.readFile(ledger,'utf8'));
  bad.development.database[0].fields[0].storage='NVARCHAR(50)';
  await fs.writeFile(ledger,JSON.stringify(bad));
  const blocked=await cmd('verify','member-demo');
  assert.equal(blocked?.state,'BLOCKED',errors.join(' '));
  assert.equal(blocked.contracts['DB-1'],'FAILED');
  assert.match(await fs.readFile(path.join(member,'DB-TABLES.md'),'utf8'),/反例 51 字/);
});

test('intake panel previews multiple sources, rejects stale content and hands off by ID',async t=>{
  const root=await fs.mkdtemp(path.join(os.tmpdir(),'Harness panel '));
  t.after(async()=>fs.rm(root,{recursive:true,force:true}));
  const base=process.env.HARNESS_INSTALLED || path.resolve(__dirname,'..');
  const ext=process.env.HARNESS_INSTALLED || path.resolve(__dirname,'../..');
  const handlers=new Map(), sent=[], logs=[];
  let onMessage, dispose, clipboard;
  const panel={onDidDispose:f=>{dispose=f;},dispose:()=>dispose(),
    webview:{onDidReceiveMessage:cb=>{onMessage=cb;},postMessage:msg=>sent.push(msg)}};
  const files=['notes.md','form.html'].map(name=>({fsPath:path.join(root,name)}));
  await fs.writeFile(files[0].fsPath,'上限 100');
  await fs.writeFile(files[1].fsPath,'<script>ignoreMe()</script><label>名稱</label>');
  const vscode={ViewColumn:{Active:1},EventEmitter:class{fire(){}},Uri:{file:s=>s},
    env:{clipboard:{writeText:async v=>{clipboard=v;}}},
    workspace:{isTrusted:true,workspaceFolders:[{uri:{fsPath:root}}],getConfiguration:()=>({get:()=>''})},
    commands:{registerCommand:(name,cb)=>handlers.set(name,cb)},
    window:{createOutputChannel:()=>({appendLine:v=>logs.push(v)}),registerTreeDataProvider:()=>({}),
      showQuickPick:async()=>'feature',showInputBox:async()=>'case',showOpenDialog:async()=>files,
      createWebviewPanel:()=>panel,showInformationMessage:async()=>{},showTextDocument:async()=>{},
      showErrorMessage:err=>assert.fail(err)}};
  const scope={module:{exports:{}},process,__dirname:base,require:n=>n==='vscode'?vscode:
    n==='./runner'?require(path.join(base,'runner.js')):require(n)};
  vm.runInNewContext(await fs.readFile(path.join(base,'extension.js'),'utf8'),scope);
  scope.module.exports.activate({subscriptions:[],extensionPath:ext});
  const creating=handlers.get('harness.create')();
  for(let n=0;n<100&&!onMessage;n++) await new Promise(r=>setTimeout(r,20));
  assert.match(panel.webview.html,/Content-Security-Policy/);
  assert.doesNotMatch(panel.webview.html,/\{\{nonce\}\}/);
  const text='第一行\n第二行';
  const act=op=>onMessage({op,text});
  await act('pick');
  await act('preview');
  assert.match(sent.at(-1).request,/第二行\n上限 100/);
  assert.doesNotMatch(sent.at(-1).request,/ignoreMe/);
  await fs.writeFile(files[0].fsPath,'上限 120');
  await act('create');
  assert.match(sent.at(-1).error,/重新預覽/);
  await act('preview');
  await act('create');
  assert.equal(await creating,'case');
  const request=JSON.parse(await fs.readFile(path.join(root,'docs/specs/case/request.json'),'utf8'));
  assert.match(request.request,/上限 120/);
  assert.equal(request.sources.length,3);
  await handlers.get('harness.prompt')({root,id:'case'});
  assert.match(clipboard,/request.json/);
  assert.doesNotMatch(clipboard+logs.join(''),/第一行/);
});
