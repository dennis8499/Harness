'use strict';
const test = require('node:test');
const assert = require('node:assert/strict');
const {execFileSync} = require('node:child_process');
const path = require('node:path');
const fs = require('node:fs/promises');
const os = require('node:os');
const {workId,run} = require('../runner');
const scripts = path.resolve(__dirname,'../../skills/harness/scripts');
const python=process.platform==='win32'?'python':'python3';

test('workspace IDs must be single safe components',()=>{
  for (const name of ['a-b','測試_02','work.2']) assert.equal(workId(name),name);
  for (const name of ['..','./a','../a','CON','nul.txt','a\\b','a/b','name.','foo & bar','-x']) {
    assert.throws(()=>workId(name));
  }
});
test('workspace IDs agree with the Python CLI on reserved names and boundaries',()=>{
  const valid=['測試_02','work.2','_','A'.repeat(80),'COM0','COM¹-ok','LPT²x'];
  const invalid=['','-a','abc.','A'.repeat(81),'CON.txt','COM1','LPT9','COM¹','com²','.','LPT².csv','lPt³.demo'];
  const names=[...valid,...invalid];
  const script = [
    'import json, sys',
    'sys.path.insert(0, sys.argv[1])',
    'from workspace import identifier',
    'def accepts(name):',
    '    try: return identifier(name) == name',
    '    except ValueError: return False',
    'print(json.dumps([accepts(s) for s in json.load(sys.stdin)]))'
  ].join('\n');
  const cli=JSON.parse(execFileSync(python,['-I','-B','-X','utf8','-c',script,scripts],
    {input:JSON.stringify(names),encoding:'utf8',windowsHide:true}));
  assert.deepEqual(cli,names.map(name=>valid.includes(name)));
  for (const name of valid) assert.equal(workId(name),name);
  for (const name of invalid) assert.throws(()=>workId(name),undefined,name);
});
test('preflight, install, create fixture and read status in real Python',async t=>{
  const root=await fs.mkdtemp(path.join(os.tmpdir(),'Harness 測試 '));
  t.after(async()=>{
    const dir = await fs.realpath(root);
    assert.equal(path.dirname(dir),await fs.realpath(os.tmpdir()));
    assert.ok(path.basename(dir).startsWith('Harness 測試 '));
    await fs.rm(dir,{recursive:true,force:true});
  });
  const invoke=(name,...args)=>run(python,root,scripts,name,args,()=>{});
  assert.equal((await invoke('install','--target',root,'--check')).action,'install');
  assert.equal((await invoke('install','--target',root)).action,'install');
  assert.equal((await invoke('install','--target',root)).action,'current');
  const req='新增 "a & b" 內容';
  await invoke('workflow','init','job-1','--title',req);
  const plan=JSON.parse(await fs.readFile(path.join(root,'.harness/specs/job-1/plan.json'),'utf8'));
  for (const name of ['docs','.verify-requirements']) await assert.rejects(fs.access(path.join(root,name)));
  assert.match(await fs.readFile(path.join(root,'.harness','.gitignore'),'utf8'),/\/backups\//);
  assert.equal(plan.request,req);
  assert.equal(plan.version,7);
  assert.deepEqual(plan.source_map,[]);
  assert.equal((await invoke('workflow','status','job-1')).phase,'discovery');
  assert.equal((await invoke('workflow','example','demo')).state,'DRAFT');
  assert.equal((await invoke('workflow','status','demo')).phase,'specification');
  await assert.rejects(invoke('workflow','example','demo'),/工作已存在/);
  await assert.rejects(invoke('workflow','status','missing'),/找不到工作目錄/);
});
test('package declares a matching handler for each palette command',async()=>{
  const json=require('../package.json');
  const vm=require('node:vm');
  const handlers=new Map();
  const vscode={window:{createOutputChannel:()=>({}),registerTreeDataProvider:()=>({})},
    EventEmitter:class {}, commands:{registerCommand:(name,cb)=>handlers.set(name,cb)}};
  const scope={module:{exports:{}},require:n=>n==='vscode'?vscode:n==='./runner'?require('../runner'):require(n)};
  vm.runInNewContext(await fs.readFile(path.join(__dirname,'../extension.js'),'utf8'),scope);
  scope.module.exports.activate({subscriptions:[],extensionPath:scripts});
  assert.deepEqual([...handlers.keys()].sort(),json.contributes.commands.map(c=>c.command).sort());
  assert.equal(json.capabilities.untrustedWorkspaces.supported,false);
});

test('read-only diagnostics return blocked reports without enabling a write command',async t=>{
  const root=await fs.mkdtemp(path.join(os.tmpdir(),'Harness views '));
  t.after(async()=>fs.rm(root,{recursive:true,force:true}));
  const invoke=(...args)=>run(python,root,scripts,'workflow',args,()=>{});
  await invoke('example','demo');
  const work=path.join(root,'.harness/specs/demo');
  const plan=JSON.parse(await fs.readFile(path.join(work,'plan.json'),'utf8'));
  const completePlan = structuredClone(plan);
  delete plan.checks[0].case_tests;
  await fs.writeFile(path.join(work,'plan.json'),JSON.stringify(plan));
  assert.equal((await invoke('preflight','demo','--environment')).state,'BLOCKED');
  await assert.rejects(invoke('preflight','demo'),/case_tests/);
  completePlan.summary_cases=['CASE-01'];
  await fs.writeFile(path.join(work,'plan.json'),JSON.stringify(completePlan));
  await assert.rejects(invoke('preflight','demo'),/ARCH-CASES.*CLAIM-2/);
  const journal=path.join(work,'progress.jsonl');
  await fs.writeFile(journal,'malformed\n');
  for(const args of [['status','demo','--brief'],['status','demo','--explain'],['summary','demo']]) {
    assert.equal((await invoke(...args)).state,'BLOCKED');
  }
  assert.equal(await fs.readFile(journal,'utf8'),'malformed\n');
  await assert.rejects(invoke('preflight','demo'));
});

test('X02 gate validates identity, schema, verdict and exit code',async t=>{
  const temp=await fs.mkdtemp(path.join(os.tmpdir(),'Harness gate '));
  t.after(async()=>fs.rm(temp,{recursive:true,force:true}));
  const file=path.join(temp,'workflow.py');
  async function simulate(code,data) {
    const raw=typeof data==='string'?data:JSON.stringify(data);
    await fs.writeFile(file,'print('+JSON.stringify(raw)+')\nraise SystemExit('+code+')\n');
    return run(python,temp,temp,'workflow',['gate','demo','--target','verify'],()=>{});
  }
  const ok={schema:1,work:'demo',target:'verify',verdict:'PASS',exit_code:0,phase:'acceptance',
            revision:'b'.repeat(64),subject:'a'.repeat(64),reasons:[],next:null,state:'READY'};
  assert.equal((await simulate(0,ok)).verdict,'PASS');
  const partial={...ok,verdict:'PASS_WITH_EXCLUSIONS',message:'可驗證範圍通過，另有 1 項未驗證',
      exclusions:[{case:'CASE-01',check:'TEST-1',category:'ui',reason:'實機畫面'}]};
  assert.equal((await simulate(0,partial)).verdict,partial.verdict);
  for(const patch of [{exclusions:[]},{message:'全部通過'},{verdict:'PASS'},{exclusions:[{}]}])
    await assert.rejects(simulate(0,{...partial,...patch}));
  for(const [index,verdict] of ['FAIL','UNVERIFIED','WAITING_DECISION'].entries()) {
    const code=index+1;
    assert.equal((await simulate(code,{...ok,verdict,exit_code:code,reasons:[{code:'TEST'}]})).verdict,verdict);
    await assert.rejects(simulate(code,ok));
  }
  for(const data of ['malformed',{...ok,work:'wrong'},{...ok,target:'plan'},{...ok,schema:2},
                     {...ok,verdict:'FAIL'},{...ok,exit_code:1},{...ok,reasons:[{}]}])
    await assert.rejects(simulate(0,data));
});
