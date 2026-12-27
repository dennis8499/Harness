'use strict';
const assert=require('node:assert/strict');
const fs=require('node:fs/promises');
const path=require('node:path');
const vs=require('vscode');

exports.run=async()=>{
  const state={vscode:vs.version,trusted:vs.workspace.isTrusted};
  try {
    assert.equal(state.trusted,false,'The negative test must run with Workspace Trust enabled');
    const root=vs.workspace.workspaceFolders[0].uri.fsPath;
    const file=path.join(process.env.HARNESS_EXTENSION,'package.json');
    const manifest=JSON.parse(await fs.readFile(file,'utf8'));
    state.extension=manifest.version;
    assert.equal(manifest.capabilities.untrustedWorkspaces.supported,false);
    const ext=vs.extensions.getExtension('local-harness.harness-workflow');
    const commands=await vs.commands.getCommands(true);
    state.registered=manifest.contributes.commands.filter(c=>commands.includes(c.command)).length;
    assert.equal(state.registered,0);
    await assert.rejects(vs.commands.executeCommand('harness.install'));
    assert.ok(!ext?.isActive);
    assert.deepEqual(await fs.readdir(root),[]);
    state.ok=true;
  } catch(error) { state.error=error.stack; throw error; }
  finally { await fs.writeFile(process.env.HARNESS_RECEIPT,JSON.stringify(state,null,2)); }
};
