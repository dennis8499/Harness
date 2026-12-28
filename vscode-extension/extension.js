'use strict';
const vscode = require('vscode');
const fs = require('node:fs/promises');
const path = require('node:path');
const {workId,run} = require('./runner');

const designs = {frontend:'FRONTEND.md',backend:'BACKEND.md',database:'DB-TABLES.md'};
const actions = {
  audit:['查看階段證據與下一步','checklist'], evidence:['產生繁中驗收報告','report'],
  replay:['乾淨環境重跑','debug-rerun'],
  guards:['檢視回歸規則','history'], publishGuard:['預覽專案回歸規則異動','diff'],
  lint:['檢查產品宣告與匯入','checklist'], gate:['查驗交付關卡','pass'],
  glossary:['檢視領域詞彙表','book'], publishGlossary:['預覽專案詞彙異動','diff'],
  explore:['探索需求缺口','search'], followUp:['檢視待確認事項','question'],
  decisions:['檢視決議與回歸案例','references'], retry:['建立交易重送範例','beaker'],
  member:['建立會員資料維護範例','beaker'],
  frontend:['開啟前端開發文件','browser'], backend:['開啟後端開發文件','server'],
  database:['開啟資料表開發文件','database'],
  install:['安裝或更新專案 Skill','extensions'], create:['建立工作','add'],
  example:['建立兩倉調撥範例','beaker'], prompt:['複製 Codex 接續指令','copy'],
  status:['檢查階段與待辦','list-tree'], verifyCases:['驗證需求並開啟 Gherkin','checklist'], verify:['執行規格驗證並產生計畫','run-all'],
  explain:['說明變動與缺少的證據','search'], preflight:['檢查工作環境','tools'],
  reviewGroups:['按情境檢視覆核資料','list-tree'], reviewSave:['保存本批覆核','save'],
  reviewCheck:['檢查覆核進度與缺漏','checklist'],
  reviewTemplate:['列出待審項目','checklist'], revisionTemplate:['預覽規格修訂範本','note'],
  summary:['檢視交付摘要','report'], trace:['檢視雙向一致性','references'],
  authorize:['登錄本版實作指示','check'], replan:['預覽重新規劃差異','diff'],
  baseline:['執行現況基準檢查','history'], scenarios:['開啟情境 JSON','json'],
  feature:['開啟 Gherkin','list-ordered'], plan:['開啟計畫書','book'], test:['執行產品測試','testing-view-icon']
};
const folders = () => vscode.workspace.workspaceFolders || [];
const verifiedHeader=/^(VERIFIED|UNVERIFIED|FAILED|WAITING_DECISION) ([0-9a-f]{64})\r?\nVERIFIED_CASES ([1-9]\d*) verification\/scenarios\.feature\r?$/m;
const specs = path.join('.harness','specs');
const directory = (root,id) => path.join(root,specs,workId(id));
const legacyHint = 'docs/specs 的舊工作請用原版續作，或另建新代號。';

async function cases(root) {
  const dir = path.join(root,specs);
  try {
    if (path.relative(path.join(await fs.realpath(root),specs),await fs.realpath(dir))) {
      throw Error('工作目錄不可經由連結。');
    }
    const entries = await fs.readdir(dir,{withFileTypes:true});
    const ids=[];
    for (const e of entries) {
      if(!e.isDirectory() || e.isSymbolicLink()) continue;
      try {
        const work=directory(root,e.name);
        const data=JSON.parse((await fs.readFile(path.join(work,'plan.json'),'utf8')).replace(/^\uFEFF/,''));
        if(data.version!==7 || data.guard_version!==1) continue;
        await fs.access(path.join(work,'context.md'));
        await fs.access(path.join(work,'verification','ledger.json'));
        const automatic=(data.checks || []).filter(c=>c.kind==='auto').map(c=>c.id);
        ids.push({id:e.name,version:data.evidence_version || data.version,automatic});
      } catch { /* Only complete Harness input sets appear here. */ }
    }
    return ids.sort((a,b)=>a.id.localeCompare(b.id));
  } catch (e) { if (e.code === 'ENOENT') return []; throw e; }
}
async function chooseRoot(arg) {
  const list = folders();
  if (!list.length) throw Error('請先開啟本機專案資料夾。');
  const selection = list.find(f=>f.uri.fsPath===arg?.root) ||
    (list.length===1 ? list[0] : await vscode.window.showWorkspaceFolderPick());
  return selection?.uri.fsPath;
}
async function open(file, preview=false) {
  const uri = vscode.Uri.file(file);
  try { await fs.access(file); } catch { throw Error('尚未產生文件，請先完成資料並執行規格驗證。'); }
  if (preview) return vscode.commands.executeCommand('markdown.showPreview',uri);
  return vscode.window.showTextDocument(uri);
}
async function requestPanel(root,python,scripts,id,kind,busy,out) {
  const template=await fs.readFile(path.join(__dirname,'media','intake.html'),'utf8');
  const nonce=require('node:crypto').randomBytes(20).toString('hex');
  const panel=vscode.window.createWebviewPanel('harness.intake','Harness · '+id,
    vscode.ViewColumn.Active,{enableScripts:true,localResourceRoots:[],retainContextWhenHidden:true});
  let files=[], hash, pending=false;
  const send=data=>panel.webview.postMessage({files:files.map(f=>path.basename(f)),...data});
  return new Promise(resolve=>{
    panel.onDidDispose(()=>resolve(undefined));
    panel.webview.onDidReceiveMessage(async msg=>{
      if(pending || !['pick','clear','preview','create'].includes(msg.op)) return;
      pending=true;
      let locked=false;
      try {
        if (!vscode.workspace.isTrusted) throw Error('請確認此工作區可信任。');
        if (msg.op==='pick' || msg.op==='clear') {
          hash=undefined;
          if(msg.op==='clear') files=[];
          else {
            const chosen=await vscode.window.showOpenDialog({canSelectMany:true,canSelectFolders:false,
              filters:{'需求與工作區參考文件':['txt','md','markdown','docx','pdf','html','htm','sql','xlsx']}});
            if(chosen) files=chosen.map(f=>f.fsPath);
          }
          return await send({});
        }
        if (busy.has(root)) throw Error('請等待現有工作完成。');
        if (msg.op==='create' && !hash) throw Error('請先預覽需求。');
        busy.add(root);
        locked=true;
        const args=[msg.op==='create'?'init':'preview',id,'--kind',kind,'--request-stdin',
          ...files.flatMap(f=>['--request-file',f])];
        if(msg.op==='create') args.push('--preview-hash',hash);
        const result=await run(python,root,scripts,'workflow',args,line=>out.appendLine(line),msg.text);
        if(msg.op==='preview'){
          hash=result.sha256;
          return await send({request:result.request,references:(result.references||[]).map(r=>r.name)});
        }
        resolve(id);
        panel.dispose();
      }catch(err){
        hash=undefined;
        await send({error:err.message});
      }finally{
        if(locked) busy.delete(root);
        pending=false;
      }
    });
    panel.webview.html=template.replaceAll('{{nonce}}',nonce);
  });
}

function activate(ctx) {
  const out = vscode.window.createOutputChannel('Harness');
  const event = new vscode.EventEmitter();
  const scripts = path.join(ctx.extensionPath,'skills','harness','scripts');
  const busy = new Set();
  const refresh = () => event.fire(undefined);
  function item(op,arg) {
    const [label,icon] = actions[op];
    const row = new vscode.TreeItem(label);
    row.iconPath = new vscode.ThemeIcon(icon);
    row.command = {command:'harness.'+op,title:label,arguments:[arg]};
    return row;
  }
  const tree = {
    onDidChangeTreeData:event.event,
    getTreeItem: node=>node,
    async getChildren(parent) {
      if (parent) {
        if (parent.work.version===8 && !parent.advanced) {
          const more = new vscode.TreeItem('進階操作',vscode.TreeItemCollapsibleState.Collapsed);
          more.work=parent.work;
          more.advanced=true;
          const visible=['audit','prompt','followUp','evidence','replay'].map(op=>item(op,parent.work));
          if(vscode.workspace.isTrusted) {
            const python=vscode.workspace.getConfiguration('harness').get('pythonPath') ||
              (process.platform==='win32'?'python':'python3');
            try {
              const info=await run(python,parent.work.root,scripts,'workflow',['guide',parent.work.id],()=>{});
              visible[0].label=info.activity+' · '+info.verdict;
              visible[0].description=info.phase+' · '+info.presentation;
              visible[0].tooltip=[info.reason,info.next].filter(Boolean).join('\n');
            } catch { visible[0].description='需核對工作資料'; }
          }
          return [...visible,more];
        }
        const ops=['status','prompt','explore','glossary','guards','publishGuard','lint','gate','followUp','publishGlossary','decisions','baseline','verifyCases','verify','plan',...Object.keys(designs),'scenarios','feature','test','trace'];
        ops.splice(2,0,'explain','preflight','reviewGroups','reviewSave','reviewCheck','reviewTemplate','authorize','replan','revisionTemplate');
        ops.push('summary');
        return ops.map(op=>item(op,parent.work));
      }
      const rows = ['install','create','member','example','retry'].map(op=>item(op));
      for (const folder of folders()) {
        const root=folder.uri.fsPath;
        for (const {id,version} of await cases(root)) {
          const row = new vscode.TreeItem(id,vscode.TreeItemCollapsibleState.Collapsed);
          row.iconPath = new vscode.ThemeIcon('folder-opened');
          row.work = {root,id,version};
          row.description = (folders().length>1 ? folder.name+' · ' : '')+'v'+version;
          rows.push(row);
        }
      }
      return rows;
    }
  };
  ctx.subscriptions.push(out,event,vscode.window.registerTreeDataProvider('harness.work',tree),
    vscode.commands.registerCommand('harness.refresh',refresh));
  async function command(op,arg) {
    if (!vscode.workspace.isTrusted) throw Error('請先確認此工作區可信任。');
    const root = await chooseRoot(arg);
    if (!root) return;
    const python = vscode.workspace.getConfiguration('harness').get('pythonPath') ||
      (process.platform==='win32'?'python':'python3');
    const invoke = (file,...args)=>run(python,root,scripts,file,args,line=>out.appendLine(line));
    if (busy.has(root)) throw Error('本專案仍有 Harness 工作執行中。');
    let id,automatic;
    if (op==='create') {
      const kind=await vscode.window.showQuickPick(['feature','bugfix','refactor'],{title:'選擇工作類型'});
      if (!kind) return;
      const name=await vscode.window.showInputBox({title:'工作代號',placeHolder:'order-retry',
        validateInput:s=>{try{workId(s);}catch(e){return e.message;}}});
      if (!name) return;
      if (!await requestPanel(root,python,scripts,workId(name),kind,busy,out)) return;
      void vscode.window.showInformationMessage('已建立工作。請複製接續指令並交由 Codex 分析。','複製指令')
        .then(action=>{if(action) return command('prompt',{root,id:name});});
      await open(path.join(directory(root,name),'plan.json'));
      refresh();
      return name;
    }
    if (op==='retry') {
      await invoke('workflow','retry-example','retry-demo');
      const result=await invoke('workflow','follow-up','retry-demo','--write');
      refresh();
      await open(path.join(directory(root,'retry-demo'),result.file));
      return 'retry-demo';
    }
    if (op==='member') {
      await invoke('workflow','member-example','member-demo');
      refresh();
      await open(path.join(directory(root,'member-demo'),'verification','ledger.json'));
      void vscode.window.showInformationMessage('會員範例已建立。檢閱後先執行現況基準，再驗證規格。');
      return 'member-demo';
    }
    if (op==='example') {
      await invoke('workflow','example','transfer-demo');
      refresh();
      await open(path.join(directory(root,'transfer-demo'),'verification','ledger.json'));
      return 'transfer-demo';
    }
    if (op!=='install') {
      const available=await cases(root);
      const ids=available.map(job=>job.id);
      if (!ids.length) throw Error('請先建立工作或範例。'+legacyHint);
      id=arg?.id || (ids.length===1 ? ids[0] : await vscode.window.showQuickPick(ids,{title:'選擇工作'}));
      if (!id) return;
      workId(id);
      if (!ids.includes(id)) throw Error('找不到 .harness/specs 下的 v7 工作。'+legacyHint);
      automatic=available.find(job=>job.id===id).automatic;
    }
    if (Object.hasOwn(designs,op)) {
      const state=await invoke('workflow','status',id);
      if (!state.revision) throw Error('尚未產生本版開發文件。');
      return open(path.join(directory(root,id),designs[op]),true);
    }
    if (op==='plan') return open(path.join(directory(root,id),'PLAN.md'),true);
    if (op==='scenarios'||op==='feature') {
      const state=await invoke('workflow','status',id,'--brief');
      const planned=state.revision && state.phase!=='recheck' && state.state!=='BLOCKED';
      if(!planned) {
        const saved=await invoke('bootstrap',path.join(specs,id),'--status');
        if(!verifiedHeader.test(saved)) throw Error('尚未產生本版已驗證情境。');
      }
      return open(path.join(directory(root,id),planned?'':'verification',op==='feature'?'scenarios.feature':'scenarios.json'));
    }
    if (op==='prompt') {
      const instruction='$harness 請接續工作 '+id+'，先查 status '+id+' --compact，必要時用 status '+id+' --brief 查看 target、can_begin、決議及下一步。'+
        '只有 begin 成功且 can_edit=true 可修改產品，交付須查 gate，逐項列出未驗證項目。失效時用 --explain，只讀取相關資料。需求回填不授權開工。交付前核對 summary '+id+'。';
      await vscode.env.clipboard.writeText(instruction+
        '讀取 .harness/specs/'+id+'/request.json 作為需求資料，執行 explore 與 glossary，核定業務詞與別名，技術名稱自行查驗。只有業務含義變動或驗證後尚待決策才用 follow-up 確認，可一次回覆多題，共用更新需另行同意。用 doctor '+id+' --compact 定位並自行補齊缺口，先由已驗證案例產生 Gherkin，再驗證架構與三層契約。第 06、09 階段須各派獨立 Review Agent，缺審只能交草稿。完成第 06 階段計畫審查，交付計畫、前端、後端、資料表文件與情境。用 trace 核對證據和逐段差異。用 review-save 保存情境證據，高風險獨立判斷。尚未取得實作指示時停在規劃，READY 時提示回覆「請開始實作」。');
      void vscode.window.showInformationMessage('已複製，請貼至目標專案的 Codex 對話。');
      return;
    }
    let stage='final',only;
    if(op==='replay') {
      stage=await vscode.window.showQuickPick(['06','11'],{title:'重跑至計畫審查 (06) 或回顧 (11)，將執行已審閱的專案命令'});
      if(!stage) return;
    }
    if (['test','verify','verifyCases','baseline'].includes(op)) {
      const msg=op==='baseline'?'將執行本工作各庫已檢閱的現況測試命令，並更新基準證據。':
        ['verify','verifyCases'].includes(op)?'將在專案準備隔離的 Python 環境並執行已檢閱的驗證模型及錯誤版本。':
        '將執行 plan.json 的產品測試，最終驗證另在暫存副本執行正確版本及產品反例。';
      const choices=op==='test'?['執行','記錄紅燈','記錄既有行為','記錄綠燈']:['執行'];
      const selected=await vscode.window.showWarningMessage(id+'　'+msg,{modal:true},...choices);
      if(!choices.includes(selected)) return;
      if(selected==='記錄既有行為') stage='baseline';
      if(selected==='記錄紅燈') stage='red';
      if(selected==='記錄綠燈') stage='green';
      if(stage!=='final' && automatic.length>1) {
        only=await vscode.window.showQuickPick(automatic,{title:id+'　'+selected+'　選擇自動檢查'});
        if(!only) return;
      }
    }
    if (busy.has(root)) throw Error('請等待現有驗證結束。');
    busy.add(root);
    out.show(true);
    try {
      return await vscode.window.withProgress({location:vscode.ProgressLocation.Notification,
        title:'Harness · '+actions[op][0]}, async()=>{
        if(['audit','evidence','replay'].includes(op)) {
          const args=op==='replay'?['replay',id,'--through',stage]:
            ['audit',id,op==='evidence'?'--write':'--explain'];
          const r=await invoke('workflow',...args);
          const line=[id,r.message || r.verdict,r.reason,r.next].filter(Boolean).join('　');
          if(r.verdict==='PASS') void vscode.window.showInformationMessage(line);
          else void vscode.window.showWarningMessage(line);
          refresh();
          if(op==='evidence') await open(path.join(directory(root,id),'ACCEPTANCE.md'),true);
          return r;
        }
        if(op==='install') {
          const before=await invoke('install','--target',root,'--check');
          if (before.action==='update' && await vscode.window.showWarningMessage(
            '更新會備份既有安裝，未完成的計畫可能需要重新驗證。',{modal:true},'更新')!=='更新') return;
          const installed=await invoke('install','--target',root);
          void vscode.window.showInformationMessage('Harness 已就緒。請在此專案開啟新的 Codex 對話。'+
            (installed.legacy?'偵測到舊版技能，建議明確使用 $harness。':''));
          return installed;
        }
        if(op==='lint'||op==='gate') {
          const target=op==='gate'?(arg?.target || await vscode.window.showQuickPick(
            ['plan','verify','accept','complete'],{title:'選擇要查驗的交付關卡'})):null;
          if(op==='gate'&&!target) return;
          const report=await invoke('workflow',op,id,...(target?['--target',target]:[]));
          const verdict=report.verdict || report.state;
          const detail=report.reasons?.map(r=>r.code).join('、') || report.diagnostics?.[0]?.reason;
          const summary=[id,target || 'lint',verdict,detail,report.message,report.exclusions?.map(x=>x.case+' '+x.reason).join('、'),report.next].filter(Boolean).join('　');
          if(verdict==='PASS') void vscode.window.showInformationMessage(summary);
          else void vscode.window.showWarningMessage(summary+'　詳見 Harness 輸出。');
          return report;
        }
        if(op==='guards'||op==='publishGuard') {
          const report=await invoke('workflow','guard',id);
          const entries=report.can_publish===false?[]:Object.keys(report.prevention?.entries || {});
          const retire=(report.active || []).map(r=>r.id);
          if(op==='guards'||(!entries.length&&!retire.length)) {
            const msg=op==='guards'?'命中 '+report.matches.length+' 項，缺漏 '+report.gaps.length+' 項':
              '目前沒有可發布的自動處置。';
            void vscode.window.showInformationMessage(id+'　'+msg+'　詳見 Harness 輸出。');
            return report;
          }
          const options=[...entries.map(key=>({label:'發布 '+key,key})),
                         ...retire.map(key=>({label:'退役 '+key,key,retire:true}))];
          const selected=options.length===1?options[0]:await vscode.window.showQuickPick(options,{title:'選擇要預覽的回歸規則'});
          if(!selected) return;
          const key=selected.key;
          const args=['--publish',key];
          if(selected.retire) {
            const reason=await vscode.window.showInputBox({title:'退役 '+key+' 的原因'});
            if(!reason?.trim()) return;
            args.splice(0,2,'--retire',key,'--reason',reason);
          }
          const preview=await invoke('workflow','guard',id,...args);
          if(preview.state!=='PREVIEW'||!preview.proposal||preview.changes.length!==1 ||
             preview.changes[0].after.id!==key) throw Error('回歸提案不完整。');
          const consent='同意更新專案回歸規則';
          const choice=await vscode.window.showWarningMessage(id+'　'+selected.label+'，影響此專案後續工作',
            {modal:true,detail:JSON.stringify(preview.changes,null,2)},consent);
          if(choice!==consent) return preview;
          return invoke('workflow','guard',id,...args,'--apply',preview.proposal,'--quote',choice);
        }
        if(op==='glossary'||op==='publishGlossary') {
          const report=await invoke('workflow','glossary',id);
          const lang=report.language;
          const counts=id+'　詞彙已核定 '+lang.confirmed+' / '+lang.total;
          if(op==='glossary') {
            const doc=await vscode.workspace.openTextDocument({language:'markdown',content:report.markdown});
            await vscode.window.showTextDocument(doc,{preview:true});
            return report;
          }
          if(!report.proposal) {
            const reason=report.publication_gaps[0] || (lang.state==='READY'?'無待更新詞彙':'請先完成詞彙盤點及核定');
            void vscode.window.showInformationMessage(counts+'　'+reason);
            return report;
          }
          const detail=report.changes.map(c=>c.id+'　'+JSON.stringify(c.before)+' → '+JSON.stringify(c.after)).join('\n');
          const consent='同意更新專案詞彙表';
          const choice=await vscode.window.showWarningMessage(
            counts+'。將更新 '+report.changes.length+' 項共用詞彙，取消可保留本次核定並繼續工作。',
            {modal:true,detail},consent);
          if(choice!==consent) return report;
          const updated=await invoke('workflow','glossary',id,'--apply',report.proposal,'--quote',choice);
          if(updated.state!=='UPDATED') throw Error(updated.reason||'更新已停止，請重新預覽。');
          void vscode.window.showInformationMessage(id+'　專案詞彙表已更新。');
          return updated;
        }
        if(op==='followUp') {
          const report=await invoke('workflow','follow-up',id,'--write');
          if (report.preserved) void vscode.window.showWarningMessage('已保留填答原稿，請合併新清單。');
          await open(path.join(directory(root,id),report.file));
          return report;
        }
        if(op==='explore'||op==='decisions') {
          const report=await invoke('workflow','explore',id);
          if(op==='decisions') {
            const trace=await invoke('workflow','trace',id);
            const rows=report.decisions.map(d=>{
              const proof=trace.regressions?.[d.id];
              return [d.id,d.text,d.case||'範圍或補件',proof?.verified?'PASS':d.case?'待實測':''].join('　');
            });
            out.appendLine(rows.join('\n')||'尚無決議');
            void vscode.window.showInformationMessage(id+'　'+(rows[0]||'尚無決議')+'　詳見 Harness 輸出');
            return {decisions:report.decisions,regressions:trace.regressions||{}};
          }
          const counts=report.candidates.length+' 組候選情境，'+report.questions.length+' 題待回覆，'+report.gaps.length+' 項缺口';
          out.appendLine([counts,...report.gaps,...report.questions.map(q=>q.id+'　'+q.prompt)].join('\n'));
          void vscode.window.showInformationMessage(id+'　'+counts+'。詳見 Harness 輸出。');
          return report;
        }
        if(op==='trace') {
          const trace=await invoke('workflow','trace',id,'--write');
          if(trace.metrics) await open(path.join(directory(root,id),'TRACEABILITY.md'),true);
          return trace;
        }
        if(op==='test') return invoke('workflow','test',id,'--stage',stage,...(only?['--only',only]:[]));
        if(op==='reviewGroups') {
          const index=await invoke('workflow','review-template',id,'--groups');
          const selection=await vscode.window.showQuickPick(Object.entries(index.groups).map(([key,row])=>({
            label:key,description:({pending:'待審',saved:'已保存',reused:'沿用'})[row.state],
            detail:row.count+' 個 ID，其中 '+row.independent.length+' 項需獨立判斷'
          })),{title:id+'　選取覆核情境'});
          if(!selection) return index;
          return invoke('workflow','review-template',id,'--group',selection.label);
        }
        if(op==='reviewSave'||op==='reviewCheck') {
          let report;
          if(op==='reviewSave') {
            const file=await vscode.window.showInputBox({title:id+'　保存覆核批次，不會送出正式結論',
              prompt:'輸入工作目錄內已填妥的 JSON 檔名',placeHolder:'batch.json'});
            if(!file?.trim()) return;
            if(!/^[\w\u4e00-\u9fff][\w.\u4e00-\u9fff-]*\.json$/i.test(file)) throw Error('請填寫工作目錄內的 JSON 檔名。');
            report=await invoke('workflow','review-save',id,'--file',file);
          } else report=await invoke('workflow','review-check',id);
          const p=report.review_progress;
          const message=id+'　'+report.state+'　已覆核 '+p.completed+'/'+p.total+' 組，涵蓋 '+p.covered+'/'+p.ids+' 個 ID';
          if(report.state==='BLOCKED') void vscode.window.showWarningMessage(message+'。請查看 Harness 輸出。');
          else void vscode.window.showInformationMessage(message);
          return report;
        }
        if(op==='reviewTemplate'||op==='revisionTemplate') {
          return invoke('workflow',op==='reviewTemplate'?'review-template':'revision-template',id);
        }
        if(op==='preflight') {
          const report=await invoke('workflow','preflight',id,'--environment');
          const problems=report.probes.filter(p=>p.level!=='OK');
          if(report.language?.state && report.language.state!=='READY')
            problems.push({detail:'詞彙 '+report.language.state});
          if(problems.length) void vscode.window.showWarningMessage(
            id+'　環境有 '+problems.length+' 項需核對，請查看 Harness 輸出。');
          else void vscode.window.showInformationMessage(id+'　環境預檢通過。');
          return report;
        }
        if(['status','explain','summary'].includes(op)) {
          const report=op==='summary'?await invoke('workflow','summary',id):
            await invoke('workflow','status',id,op==='status'?'--brief':'--explain');
          const p=report.review_progress;
          const start=report.start_instruction && ![report.message,report.next].some(s=>s?.includes(report.start_instruction));
          const message=[id,report.state,start && ('如要開工，請回覆「'+report.start_instruction+'」'),
            p && ('已覆核 '+p.completed+'/'+p.total+' 組'),report.language && ('詞彙 '+report.language.confirmed+'/'+report.language.total),report.message,report.blockers?.[0],report.next].filter(Boolean).join('　');
          if(report.exclusions?.length || ['BLOCKED','FAILED','FAIL'].includes(report.state)) void vscode.window.showWarningMessage(message);
          else void vscode.window.showInformationMessage(message);
          return report;
        }
        if(op==='authorize') {
          const state=await invoke('workflow','status',id);
          if(state.phase!=='plan-review'||state.state!=='READY') throw Error('請先完成本版計畫審查。');
          if(state.can_begin) return state;
          const quote=await vscode.window.showInputBox({
            title:id+'　登錄實作指示　'+state.revision.slice(0,12),
            prompt:'輸入本版實作指示後，可由 Codex 開工。取消會維持規劃終點。',
            placeHolder:'請開始實作'
          });
          if(!quote?.trim()) return;
          const grant=await invoke('workflow','authorize',id,'--revision',state.revision,
            '--source','reply','--quote',quote);
          void vscode.window.showInformationMessage(id+'　已登錄本版實作指示，產品檔案尚未修改。');
          return grant;
        }
        if(op==='replan') {
          const preview=await invoke('workflow','replan',id);
          const counts=Object.values(preview.impact).map(r=>r.expanded.length);
          const message=id+'　待納入 '+counts.reduce((n,m)=>n+m,0)+' 個已修改檔案。詳見 Harness 輸出。';
          if(preview.blockers.length) void vscode.window.showWarningMessage(message+preview.blockers[0]);
          else void vscode.window.showInformationMessage(message);
          return preview;
        }
        if(op==='verify'||op==='verifyCases') {
          const scan=await invoke('workflow','explore',id);
          if (scan.language.state!=='READY' || (!scan.rules.length && scan.questions.length)) {
            const sheet=await invoke('workflow','follow-up',id,'--write');
            await open(path.join(directory(root,id),sheet.file));
            return sheet;
          }
          if(op==='verifyCases') {
            const output=await invoke('bootstrap',path.join(specs,id));
            // A missing architecture or a stale plan must not hide newly verified requirements.
            const current=output.match(verifiedHeader);
            if(!current) {
              void vscode.window.showWarningMessage(id+'　尚無本版驗證情境，請查看 Harness 輸出。');
              return {work:id,verified_cases:false};
            }
            const checked=await invoke('bootstrap',path.join(specs,id),'--status');
            if(checked.match(verifiedHeader)?.[0]!==current[0]) throw Error('需求驗證結果已變動，請重驗。');
            await open(path.join(directory(root,id),'verification','scenarios.feature'));
            void vscode.window.showInformationMessage(id+'　已產生需求情境，請核對待實測項目及架構。');
            return {work:id,verified_cases:true,verification:current[1],subject:current[2],count:Number(current[3])};
          }
          await invoke('workflow','preflight',id);
          await invoke('bootstrap',path.join(specs,id));
          const result=await invoke('workflow','plan',id);
          if(result.contracts) {
            const label=Object.entries(result.contracts).map(([k,v])=>k+' '+v).join(' · ');
            const summary=id+'　'+result.state+'　'+(result.can_begin?'可依本版開工　':
              result.target==='plan'?'規劃階段　':'')+label;
            if(result.blockers?.length) void vscode.window.showWarningMessage(summary+'　'+result.blockers[0]);
            else void vscode.window.showInformationMessage(summary);
          }
          await open(path.join(directory(root,id),'PLAN.md'),true);
          return result;
        }
        return invoke('workflow',op,id);
      });
    } finally { busy.delete(root); refresh(); }
  }
  for(const op of Object.keys(actions)) {
    ctx.subscriptions.push(vscode.commands.registerCommand('harness.'+op,async arg=>{
      try { return await command(op,arg); }
      catch(err) {
        out.appendLine(err.message);
        void vscode.window.showErrorMessage('Harness · '+err.message);
        return undefined;
      }
    }));
  }
}
module.exports = {activate};
