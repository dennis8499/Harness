'use strict';
// Simulated VS Code dialog choices, real files, installer, Python bootstrap and model engines.
const test = require('node:test');
const assert = require('node:assert/strict');
const path = require('node:path');
const os = require('node:os');
const fs = require('node:fs/promises');
const vm = require('node:vm');

test('restricted workspaces block every workflow command before running Python or writing files',async t=>{
  const root=await fs.mkdtemp(path.join(os.tmpdir(),'Harness restricted '));
  t.after(async()=>fs.rmdir(root));
  const base=process.env.HARNESS_INSTALLED || path.resolve(__dirname,'..');
  const handlers=new Map(), errors=[], calls=[];
  const vscode={
    workspace:{isTrusted:false,workspaceFolders:[{uri:{fsPath:root}}]},
    window:{createOutputChannel:()=>({appendLine(){}}),registerTreeDataProvider:()=>({}),
      showErrorMessage:s=>errors.push(s)},
    EventEmitter:class {},commands:{registerCommand:(name,cb)=>handlers.set(name,cb)}
  };
  const runner={...require(path.join(base,'runner.js')),run:(...args)=>calls.push(args)};
  const scope={module:{exports:{}},process,__dirname:base,require:n=>n==='vscode'?vscode:
    n==='./runner'?runner:require(n)};
  vm.runInNewContext(await fs.readFile(path.join(base,'extension.js'),'utf8'),scope);
  scope.module.exports.activate({subscriptions:[],extensionPath:base});
  const manifest=JSON.parse(await fs.readFile(path.join(base,'package.json'),'utf8'));
  assert.equal(manifest.capabilities.untrustedWorkspaces.supported,false);
  for(const {command} of manifest.contributes.commands){
    if(command==='harness.refresh') continue; // Only fires the tree refresh event.
    assert.equal(await handlers.get(command)({root,id:'example'}),undefined,command);
    assert.match(errors.shift(),/工作區可信任/,command);
  }
  assert.deepEqual(calls,[]);
  assert.deepEqual(await fs.readdir(root),[]);
});

test('specification command: cancel, run, retain historical work and fail closed at preflight',
     {timeout:600000},async t=>{
  const root = await fs.mkdtemp(path.join(os.tmpdir(),'Harness commands '));
  // Leave room for pip's nested license files under the hashed environment directory on Windows.
  const home = await fs.mkdtemp(path.join(os.tmpdir(),'h-'));
  const keys=['HOME','USERPROFILE','UV_CACHE_DIR','PIP_CACHE_DIR'];
  const previous=Object.fromEntries(keys.map(key=>[key,process.env[key]]));
  Object.assign(process.env,{HOME:home,USERPROFILE:home,UV_CACHE_DIR:path.join(home,'uv-cache'),
    PIP_CACHE_DIR:path.join(home,'pip-cache')});
  t.after(async()=>{
    for(const key of keys) {
      if(previous[key]===undefined) delete process.env[key];
      else process.env[key]=previous[key];
    }
    const dir = await fs.realpath(root);
    assert.equal(path.dirname(dir),await fs.realpath(os.tmpdir()));
    assert.ok(path.basename(dir).startsWith('Harness commands '));
    await fs.rm(dir,{recursive:true,force:true});
    const homeDir=await fs.realpath(home);
    assert.equal(path.dirname(homeDir),await fs.realpath(os.tmpdir()));
    assert.equal(path.basename(homeDir),path.basename(home));
    await fs.rm(homeDir,{recursive:true,force:true});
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
      showTextDocument:async uri=>uri, withProgress:async(_,cb)=>cb()},
    workspace:{isTrusted:true,workspaceFolders:[{uri:{fsPath:root}}],getConfiguration:()=>({get:()=>''}),
      openTextDocument:async doc=>{assert.match(doc.content,/統一領域語言/);return doc;}},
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
  await fs.writeFile(path.join(legacy,'plan.json'),'{"version":6,"guard_version":1}');
  await fs.writeFile(path.join(legacy,'context.md'),'old');
  await fs.writeFile(path.join(legacy,'verification','ledger.json'),'{}');
  assert.equal((await cmd('install'))?.action,'install',errors.join(' '));
  assert.equal(await cmd('example'),'transfer-demo');
  assert.equal((await cmd('explore')).candidates[0].kind,'transfer');
  assert.equal((await cmd('followUp')).file,'FOLLOW-UP.md');
  assert.equal((await cmd('decisions')).decisions.length,0);
  const work=path.join(root,'.harness','specs','transfer-demo');
  const language=(await cmd('glossary')).language;
  assert.equal(language.confirmed,3);
  assert.equal(language.technical,1);
  assert.equal((await cmd('publishGlossary')).proposal,null);
  assert.equal((await cmd('preflight')).state,'READY');
  assert.equal((await cmd('summary')).state,'UNVERIFIED');
  await cmd('verify');
  assert.equal(previews.length,0);
  await assert.rejects(fs.access(path.join(root,'.verify-requirements','.venv')));
  confirm='執行';
  await cmd('verify','legacy');
  assert.equal(errors.length,1);
  assert.match(errors[0],/原版續作/);
  assert.equal(await fs.readFile(path.join(legacy,'development-spec.md'),'utf8'),'old');
  const inputFile=path.join(work,'plan.json');
  const originalInput=await fs.readFile(inputFile,'utf8');
  const incomplete=JSON.parse(originalInput);
  delete incomplete.architecture;
  incomplete.tasks=[];
  incomplete.checks=[];
  await fs.writeFile(inputFile,JSON.stringify(incomplete));
  const verified=await cmd('verifyCases');
  assert.equal(verified?.verified_cases,true,errors.join(' '));
  assert.equal(verified?.verification,'UNVERIFIED');
  assert.equal(verified?.count,5);
  assert.equal(await cmd('feature'),path.join(work,'verification','scenarios.feature'));
  assert.equal(await cmd('scenarios'),path.join(work,'verification','scenarios.json'));
  await fs.writeFile(inputFile,originalInput);
  await fs.access(path.join(work,'verification','scenarios.feature'));
  await assert.rejects(fs.access(path.join(work,'PLAN.md')));
  assert.equal((await cmd('verify'))?.state,'PENDING',errors.join(' ')+' '+logs.slice(-2).join(' '));
  assert.equal(previews.length,1);
  assert.equal(previews[0][0],'markdown.showPreview');
  const results=path.join(work,'verification','results.json');
  const raw=await fs.readFile(results,'utf8');
  assert.ok(JSON.parse(raw).rerun_command.endsWith('.harness/specs/transfer-demo'));
  assert.equal(JSON.parse(raw).status,'VERIFIED');
  assert.equal(JSON.parse(raw).checks.filter(r=>r.engine==='mutation'&&r.status==='PASS').length,4);
  const data=JSON.parse(await fs.readFile(path.join(work,'scenarios.json'),'utf8'));
  assert.equal(data.scenarios.length,5);
  assert.equal(data.revision,(await cmd('status')).revision);
  assert.equal((await cmd('status')).target,'plan');
  assert.deepEqual((await cmd('explain')).changed_inputs,[]);
  assert.equal((await cmd('summary')).state,'DRAFT');
  assert.deepEqual((await cmd('trace')).metrics.faults,[0,3]);
  assert.match(await fs.readFile(path.join(work,'TRACEABILITY.md'),'utf8'),/CLAIM-3/);
  const template=await cmd('reviewTemplate');
  assert.ok(template,errors.join(' ')+' '+logs.slice(-1));
  assert.deepEqual(template.checklist['CASE-01'].links,['AC-1']);
  assert.equal((await cmd('revisionTemplate')).base,data.revision);
  assert.match(await fs.readFile(path.join(work,'scenarios.feature'),'utf8'),/@CASE-05/);
  assert.equal(await cmd('scenarios'),path.join(work,'scenarios.json'));
  assert.equal(await cmd('feature'),path.join(work,'scenarios.feature'));
  assert.equal(errors.length,1);
  confirm=undefined;
  assert.equal(await cmd('baseline'),undefined);
  confirm='執行';
  assert.equal((await cmd('baseline')).state,'MEASURED');
  await fs.writeFile(path.join(work,'progress.jsonl'),'incomplete\n');
  assert.equal((await cmd('summary')).state,'BLOCKED');
  assert.equal((await cmd('explain')).state,'BLOCKED');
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
  const member=path.join(root,'.harness/specs/member-demo');
  const ledger=path.join(member,'verification/ledger.json');
  const bad=JSON.parse(await fs.readFile(ledger,'utf8'));
  bad.development.database[0].fields[0].storage='NVARCHAR(50)';
  await fs.writeFile(ledger,JSON.stringify(bad));
  const blocked=await cmd('verify','member-demo');
  assert.equal(blocked?.state,'BLOCKED',errors.join(' '));
  assert.equal(blocked.contracts['DB-1'],'FAILED');
  assert.equal(await cmd('retry'),'retry-demo');
  assert.equal((await cmd('explore','retry-demo')).questions[0].id,'Q-01');
  assert.match(await fs.readFile(path.join(member,'DB-TABLES.md'),'utf8'),/反例 51 字/);
  const before=await fs.readFile(path.join(member,'verification/results.json'),'utf8');
  bad.language.items.push({id:'ALIAS-extra',name:'新稱呼',term:'TERM-001',source:'SRC-1',quote:'顯示名稱'});
  await fs.writeFile(ledger,JSON.stringify(bad));
  const waiting=await cmd('verify','member-demo');
  assert.equal(waiting?.language.state,'WAITING_DECISION',errors.join(' '));
  assert.match(await fs.readFile(path.join(member,waiting.file),'utf8'),/Q-UL-ALIAS-extra/);
  assert.equal(await fs.readFile(path.join(member,'verification/results.json'),'utf8'),before);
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
  const files=['notes.md','form.html','table.sql','template.xlsx'].map(name=>({fsPath:path.join(root,name)}));
  await fs.writeFile(files[0].fsPath,'上限 100');
  await fs.writeFile(files[1].fsPath,'<script>ignoreMe()</script><label>名稱</label>');
  await fs.writeFile(files[2].fsPath,'CREATE TABLE example(id int)');
  await fs.writeFile(files[3].fsPath,'opaque reference');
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
  await assert.rejects(fs.access(path.join(root,'.harness')));
  assert.match(sent.at(-1).request,/第二行\n上限 100/);
  assert.doesNotMatch(sent.at(-1).request,/ignoreMe/);
  assert.doesNotMatch(sent.at(-1).request,/CREATE TABLE|opaque reference/);
  assert.deepEqual(Array.from(sent.at(-1).references),['table.sql','template.xlsx']);
  vscode.workspace.isTrusted=false;
  await act('create');
  assert.match(sent.at(-1).error,/工作區可信任/);
  await act('preview');
  assert.match(sent.at(-1).error,/工作區可信任/);
  await assert.rejects(fs.access(path.join(root,'.harness')));
  vscode.workspace.isTrusted=true;
  await act('create');
  assert.match(sent.at(-1).error,/先預覽/);
  await act('preview');
  await fs.writeFile(files[0].fsPath,'上限 120');
  await act('create');
  assert.match(sent.at(-1).error,/重新預覽/);
  await act('preview');
  await act('create');
  assert.equal(await creating,'case');
  const request=JSON.parse(await fs.readFile(path.join(root,'.harness/specs/case/request.json'),'utf8'));
  assert.match(request.request,/上限 120/);
  assert.equal(request.sources.length,3);
  assert.equal(request.references.length,2);
  await handlers.get('harness.prompt')({root,id:'case'});
  assert.ok(clipboard.includes('.harness/specs/case/request.json'));
  await assert.rejects(fs.access(path.join(root,'docs')));
  assert.match(clipboard,/can_begin/);
  assert.match(clipboard,/status case --brief/);
  assert.match(clipboard,/--explain/);
  assert.match(clipboard,/summary case/);
  assert.match(clipboard,/doctor case --compact/);
  assert.match(clipboard,/技術名稱自行查驗/);
  assert.match(clipboard,/請開始實作/);
  assert.match(clipboard,/review-save/);
  assert.match(clipboard,/第 06 階段計畫審查/);
  assert.doesNotMatch(clipboard+logs.join(''),/第一行/);
});

test('explicit grant, replan preview and product test stages stay separate',async t=>{
  const root=await fs.mkdtemp(path.join(os.tmpdir(),'Harness controls '));
  t.after(async()=>fs.rm(root,{recursive:true,force:true}));
  const work=path.join(root,'.harness','specs','demo');
  await fs.mkdir(path.join(work,'verification'),{recursive:true});
  for (const name of ['context.md','verification/ledger.json','plan.json'])
    await fs.writeFile(path.join(work,name),'{"version":7,"guard_version":1}');
  const handlers=new Map(),calls=[];
  let quote,choice,retirement=false;
  const run=async(_python,_root,_scripts,_file,args)=>{
    calls.push([...args]);
    if(args[0]==='status') return {phase:'plan-review',state:'READY',revision:'abcd',can_begin:false,start_instruction:'請開始實作'};
    if(args[0]==='review-template') return {groups:{'CASE-A':{count:3,independent:[],state:'pending'}}};
    if(['review-save','review-check'].includes(args[0])) return {state:args[0]==='review-check'?'BLOCKED':'SAVED',
      review_progress:{completed:1,total:3,covered:3,ids:8}};
    if(args[0]==='replan') return {impact:{app:{expanded:['Enums.cs']}},blockers:[]};
    if(args[0]==='authorize') return {can_begin:true};
    if(args[0]==='guard') return args.includes('--apply')?{state:'UPDATED'}:
      (args.includes('--publish')||args.includes('--retire'))?{state:'PREVIEW',proposal:'preview',changes:[{after:{id:'REG-1'}}]}:
      retirement?{active:[{id:'REG-1'}]}:{prevention:{entries:{'REG-1':{}}}};
    if(args[0]==='glossary') return args.includes('--apply')?{state:'UPDATED'}:
      {proposal:'abc',language:{confirmed:1,total:1},changes:[{id:'TERM-1',before:null,after:{name:'庫存'}}]};
  };
  const vscode={EventEmitter:class{fire(){}},ProgressLocation:{Notification:1},
    workspace:{isTrusted:true,workspaceFolders:[{uri:{fsPath:root}}],getConfiguration:()=>({get:()=>''})},
    window:{createOutputChannel:()=>({show(){},appendLine(){}}),registerTreeDataProvider:()=>({}),
      showQuickPick:async rows=>rows[0],showInputBox:async()=>quote,showWarningMessage:async()=>choice,
      withProgress:async(_,cb)=>cb(),showInformationMessage:()=>{},showErrorMessage:err=>assert.fail(err)},
    commands:{registerCommand:(name,cb)=>handlers.set(name,cb)}};
  const scope={module:{exports:{}},process,require:n=>n==='vscode'?vscode:n==='./runner'?
    {...require('../runner'),run}:require(n)};
  const base=process.env.HARNESS_INSTALLED || path.resolve(__dirname,'..');
  vm.runInNewContext(await fs.readFile(path.join(base,'extension.js'),'utf8'),scope);
  scope.module.exports.activate({subscriptions:[],extensionPath:base});
  const cmd=op=>handlers.get('harness.'+op)({root,id:'demo'});
  await cmd('authorize');
  assert.deepEqual(calls,[['status','demo']]);
  await cmd('reviewGroups');
  assert.deepEqual(calls.slice(-2),[['review-template','demo','--groups'],['review-template','demo','--group','CASE-A']]);
  await cmd('reviewSave');
  assert.equal(calls.at(-1)[0],'review-template');
  quote='batch.json';
  assert.equal((await cmd('reviewSave')).state,'SAVED');
  assert.deepEqual(calls.at(-1),['review-save','demo','--file','batch.json']);
  assert.equal((await cmd('reviewCheck')).state,'BLOCKED');
  assert.deepEqual(calls.at(-1),['review-check','demo']);
  quote='請實作';
  assert.equal((await cmd('authorize')).can_begin,true);
  assert.deepEqual(calls.at(-1),['authorize','demo','--revision','abcd','--source','reply','--quote',quote]);
  await cmd('replan');
  assert.deepEqual(calls.at(-1),['replan','demo']);
  await cmd('publishGlossary');
  assert.deepEqual(calls.at(-1),['glossary','demo']);
  choice='同意更新專案詞彙表';
  assert.equal((await cmd('publishGlossary')).state,'UPDATED');
  assert.deepEqual(calls.at(-1),['glossary','demo','--apply','abc','--quote',choice]);
  assert.equal((await cmd('publishGuard')).state,'PREVIEW');
  assert.deepEqual(calls.at(-1),['guard','demo','--publish','REG-1']);
  choice='同意更新專案回歸規則';
  assert.equal((await cmd('publishGuard')).state,'UPDATED');
  assert.deepEqual(calls.at(-1),['guard','demo','--publish','REG-1','--apply','preview','--quote',choice]);
  retirement=true;
  quote='已移除舊入口';
  choice=undefined;
  assert.equal((await cmd('publishGuard')).state,'PREVIEW');
  assert.deepEqual(calls.at(-1),['guard','demo','--retire','REG-1','--reason',quote]);
  choice='同意更新專案回歸規則';
  assert.equal((await cmd('publishGuard')).state,'UPDATED');
  assert.deepEqual(calls.at(-1),['guard','demo','--retire','REG-1','--reason',quote,'--apply','preview','--quote',choice]);
  for(const [selection,stage] of [['記錄紅燈','red'],['記錄綠燈','green'],['執行','final']]) {
    choice=selection;
    await cmd('test');
    assert.deepEqual(calls.at(-1),['test','demo','--stage',stage]);
  }
  const checks=[{kind:'human',id:'UI'},{kind:'auto',id:'NEW'},{kind:'auto',id:'OLD'}];
  await fs.writeFile(path.join(work,'plan.json'),JSON.stringify({version:7,guard_version:1,checks}));
  for(const [selection,stage,only] of [['記錄紅燈','red','NEW'],['記錄既有行為','baseline','OLD'],['記錄綠燈','green','NEW']]) {
    choice=selection;
    vscode.window.showQuickPick=async rows=>{
      assert.deepEqual([...rows],['NEW','OLD']);
      return only;
    };
    await cmd('test');
    assert.deepEqual(calls.at(-1),['test','demo','--stage',stage,'--only',only]);
  }
  vscode.window.showQuickPick=async()=>undefined;
  const count=calls.length;
  await cmd('test');
  assert.equal(calls.length,count);
  choice='執行';
  await cmd('test');
  assert.deepEqual(calls.at(-1),['test','demo','--stage','final']);
  assert.equal(calls.some(args=>args[0]==='begin'),false);
});
