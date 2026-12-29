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
    assert.ok(registered.includes('harness.verifyCases'));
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
    const work='.harness/specs/transfer-demo';
    for (const name of ['docs','.verify-requirements']) await assert.rejects(fs.access(path.join(root,name)));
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
    const pending=await call('reviewCheck');
    assert.equal(pending.state,'BLOCKED');
    assert.equal(pending.review_progress.ids,38);
    assert.equal(pending.review_progress.completed,0);
    assert.deepEqual(pending,JSON.parse((await promisify(execFile)(process.env.HARNESS_PYTHON,
      ['-I','-B','-X','utf8',path.join(scripts,'workflow.py'),'review-check','transfer-demo'],
      {cwd:root,windowsHide:true,timeout:30000}).catch(e=>{assert.equal(e.code,2);return e;})).stdout));
    state.pendingGroups=pending.review_progress.remaining;
    const template=await call('reviewTemplate');
    assert.equal(template.subject,draft.revision);
    assert.equal(template.verdict,undefined);
    state.checklist=Object.keys(template.checklist).length;
    assert.equal(state.checklist,38);
    for (const key of ['ARCH-CASES','ARCH-C1','ARCH-C2','ARCH-C3']) assert.ok(template.checklist[key]);
    assert.ok(template.checklist['TERM-001']);
    state.language=(await call('glossary')).language.confirmed;
    assert.equal(state.language,3);
    assert.equal((await call('publishGlossary')).proposal,null);
    assert.match(await fs.readFile(path.join(root,work,'GLOSSARY.md'),'utf8'),/ALIAS-001/);
    assert.match(await fs.readFile(path.join(root,work,'PLAN.md'),'utf8'),/兩倉調撥/);
    assert.equal(results.checks.filter(c=>c.engine==='mutation'&&c.status==='PASS').length,4);
    assert.deepEqual((await call('trace')).metrics.evidence,[0,3]);
    await call('scenarios');
    await call('feature');
    state.scenarios=JSON.parse(await fs.readFile(path.join(root,work,'scenarios.json'),'utf8')).scenarios.length;
    assert.equal(state.scenarios,5);
    assert.match(await fs.readFile(path.join(root,work,'scenarios.feature'),'utf8'),/@CASE-04/);
    await call('plan');
    const gate=await vs.commands.executeCommand('harness.gate',{root,id:'transfer-demo',target:'complete'});
    assert.equal(gate.exit_code,2);
    assert.equal((await call('guards')).matches.length,0);
    assert.equal((await call('publishGuard')).proposal,null);
    await assert.rejects(fs.access(path.join(root,'.harness','guards.json')));
    await promisify(execFile)(process.env.HARNESS_PYTHON,['-I','-B','-X','utf8','-c',[
      'import sys,pathlib',
      'sys.path.insert(0, str(pathlib.Path(sys.argv[1]).parent/"tests"))',
      'import test_workflow as t',
      'f=t.Case()',
      'f.root=pathlib.Path.cwd()',
      'f.work=f.root/".harness/specs/demo"',
      'f.v=f.work/"verification"',
      'f.op("example")',
      'f.ledger=t.read_json(f.v/"ledger.json")',
      'f.plan=t.read_json(f.work/"plan.json")',
      'f.start()',
      'f.code()',
      '(f.root/"stock.py").write_bytes(t.PRODUCT.encode()+b"class NewDto: pass")'
    ].join('\n'),scripts],{cwd:root,windowsHide:true,timeout:300000});
    const lint=await vs.commands.executeCommand('harness.lint',{root,id:'demo'});
    assert.equal(lint.state,'FAIL');
    try {
      await run('workflow.py','lint','demo');
      assert.fail('CLI should reject NewDto');
    } catch (error) {
      assert.equal(error.code,1);
      assert.deepEqual(lint,JSON.parse(error.stdout));
    }
    state.newCommands={guards:true,publishPreview:true,gate:gate.verdict,lint:lint.diagnostics[0].rule};
    await fs.unlink(path.join(root,'stock.py'));
    await fs.unlink(path.join(root,'test_stock.py'));
    assert.equal(await call('member'),'member-demo');
    const member='.harness/specs/member-demo';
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
    await run('workflow.py','init','v8-acceptance','--title','請修正退款金額','--kind','bugfix');
    const strict={root,id:'v8-acceptance'};
    const audit=await vs.commands.executeCommand('harness.audit',strict);
    assert.equal(audit.verdict,'UNVERIFIED');
    assert.equal(audit.phases.length,11);
    assert.equal(audit.presentation,'詳細');
    await assert.rejects(run('workflow.py','audit',strict.id,'--explain'),error=>{
      assert.equal(error.code,2);
      state.cliAudit={exit:error.code,result:JSON.parse(error.stdout)};
      assert.deepEqual(state.cliAudit.result,audit);
      return true;
    });
    const written=await vs.commands.executeCommand('harness.evidence',strict);
    const {evidence,...summary}=audit;
    assert.deepEqual(evidence,[]);
    assert.deepEqual(written,summary);
    const overview=await fs.readFile(path.join(root,'.harness/specs',strict.id,'ACCEPTANCE.md'),'utf8');
    assert.ok(overview.includes(audit.verdict) && overview.includes('11 回顧改善'));
    assert.ok(overview.startsWith('# '+strict.id+' ・ '+audit.message+'\n'));
    assert.ok(overview.includes('workflow.py '+audit.next));
    const rows=overview.split('\n').filter(line=>/^\|\d{2} /.test(line));
    assert.deepEqual(rows.map(line=>line.split('|').slice(1,3)),
      audit.phases.map(p=>[p.phase+' '+p.name,p.state]));
    // Keep the three observations so the comparison can be repeated outside the extension host.
    state.extensionAudit=audit;
    state.writtenAudit=written;
    state.acceptance=overview;
    state.audit={phase:audit.next_phase,verdict:audit.verdict,cli:true,report:true,phases:audit.phases.length};
    state.ok=true;
  } catch(error) { state.error=error.stack; throw error; }
  finally { await fs.writeFile(receipt,JSON.stringify(state,null,2)); }
};
