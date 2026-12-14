const vscode = require("vscode");
const fs = require("node:fs/promises");
const path = require("node:path");
const os = require("node:os");
const {randomBytes} = require("node:crypto");
const exec = require("node:util").promisify(require("node:child_process").execFile);

async function stageAssembly(root,temp,components) {
  if (!root || !Array.isArray(components) || components.length>24)
    throw Error("Buka folder proyek dengan sumber komponen di output.");
  const done=new Set();
  for(const {part_id,hash} of components){
    if(!/^[A-Z][A-Z0-9_-]{0,39}$/.test(part_id)||!/^\w{64}$/.test(hash)) throw Error("Referensi komponen tidak valid");
    if(done.has(hash))continue;
    const parent=path.join(root,"output",part_id);
    for(const revision of await fs.readdir(parent)){
      if(!/^Rev-[A-Z]{1,3}$/.test(revision))continue;
      const src=path.join(parent,revision);
      const manifest=JSON.parse(await fs.readFile(path.join(src,"manifest.json"),"utf8"));
      if(manifest.hash!==hash)continue;
      const dst=path.join(temp,"output",part_id,revision);
      await fs.mkdir(dst,{recursive:true});
      for(const name of ["manifest.json","manifest.sha256",...Object.keys(manifest.checksums)]){
        if(!/^[a-z]+\.[a-z0-9]+$/.test(name))throw Error("Nama file tidak valid");
        await fs.copyFile(path.join(src,name),path.join(dst,name));
      }
      done.add(hash);
      break;
    }
    if(!done.has(hash))throw Error("Revisi komponen tidak ditemukan: "+part_id);
  }
}

async function build(uri, temp) {
  const root = vscode.workspace.getWorkspaceFolder(uri)?.uri.fsPath;
  const local = process.platform === "win32" ? "Scripts/rekacad.exe" : "bin/rekacad";
  const candidate = root && path.join(root, ".venv", local);
  const engine = candidate && await fs.stat(candidate).catch(()=>null) ? candidate : "rekacad";
  const json = /\.json$/i.test(uri.fsPath);
  if ((await fs.stat(uri.fsPath)).size > (json ? 65536 : 20000000)) throw Error("File terlalu besar");
  if (json) {
    const input = JSON.parse(await fs.readFile(uri.fsPath, "utf8"));
    if (input.source_kind && input.source_kind !== "text") throw Error("Gunakan alur konfirmasi sketsa di CLI");
    const spec = input.spec ?? input;
    if (spec.family==="assembly") await stageAssembly(root,temp,spec.components);
    if (spec.revision !== "A") throw Error("Untuk revisi setelah A, buka model.step");
    await fs.writeFile(path.join(temp,"request.json"),JSON.stringify({spec,request_id:"preview"}));
  } else await fs.copyFile(uri.fsPath, path.join(temp,"source.step"));
  const args = json ? ["call","build_part","request.json"] : ["import-step","source.step","PREVIEW"];
  const result = await exec(engine,args,{cwd:temp,windowsHide:true,timeout:85000}).catch(err=>{
    if (err.stdout) throw Error(err.stdout.slice(0,700));
    throw err;
  });
  const {part_id} = JSON.parse(result.stdout);
  if (!/^[A-Z][A-Z0-9_-]{0,39}$/.test(part_id)) throw Error("ID model invalid");
  const dir = path.join(temp,"output",part_id,"Rev-A");
  const nonce = randomBytes(20).toString("hex");
  const csp = "default-src 'none'; img-src data: blob:; style-src 'unsafe-inline'; script-src 'nonce-"+nonce+"';";
  const html = (await fs.readFile(path.join(dir,"preview.html"),"utf8"))
    .replace("<title>",'<meta http-equiv="Content-Security-Policy" content="'+csp+'"><title>')
    .replace("<script>",'<script nonce="'+nonce+'">');
  return {dir,html};
}

function preview(uri = vscode.window.activeTextEditor?.document.uri) {
  if (!vscode.workspace.isTrusted || uri?.scheme !== "file" || !/\.(json|step|stp)$/i.test(uri.fsPath))
    return vscode.window.showErrorMessage("Pilih JSON RekaCAD atau STEP dalam workspace tepercaya.");
  const title = "3D | "+path.basename(uri.fsPath);
  const panel = vscode.window.createWebviewPanel("rekacad",title,vscode.ViewColumn.Beside,
    {enableScripts:true,localResourceRoots:[],retainContextWhenHidden:true});
  const notice = text => `<meta http-equiv="Content-Security-Policy" content="default-src 'none'"><p>${text}</p>`;
  panel.webview.html=notice("RekaCAD &middot; Memeriksa geometri...");
  let current, disposed=false, running=false, generation=0, timer;
  const clean = temp => temp && fs.rm(temp,{recursive:true,force:true,maxRetries:3}).catch(()=>{});
  async function refresh() {
    if (running || disposed) return;
    running=true;
    const version=generation;
    let temp;
    try {
      panel.title="Memproses | "+title;
      temp=await fs.mkdtemp(path.join(os.tmpdir(),"rekacad-"));
      const {dir,html}=await build(uri,temp);
      if (disposed || generation!==version) return;
      const previous=current;
      current={temp,dir,version};
      temp=undefined;
      panel.webview.html=html;
      panel.title=title;
      await clean(previous?.temp);
    } catch(e) {
      if (!disposed && version===generation) {
        panel.title="Gagal | "+title;
        if (!current) panel.webview.html=notice("Model gagal dibuat. Periksa input dan instalasi RekaCAD, lalu simpan ulang.");
        vscode.window.showErrorMessage("RekaCAD: "+e.message);
      }
    } finally {
      await clean(temp);
      running=false;
      if (!disposed && generation!==version) void refresh();
    }
  }
  const watcher=vscode.workspace.createFileSystemWatcher(new vscode.RelativePattern(path.dirname(uri.fsPath),"*"));
  function changed(file){
    if (file.fsPath!==uri.fsPath) return;
    generation++;
    clearTimeout(timer);
    timer=setTimeout(refresh,350);
  }
  watcher.onDidChange(changed);
  watcher.onDidCreate(changed);
  watcher.onDidDelete(changed);
  panel.onDidDispose(()=>{disposed=true;clearTimeout(timer);watcher.dispose();void clean(current?.temp)});
  let ready;
  const rendered=new Promise(resolve=>{ready=resolve});
  panel.onDidDispose(()=>ready(false));
  panel.webview.onDidReceiveMessage(async ({save,ready:loaded})=>{
    if (loaded) return ready(true);
    if (!/^(model\.(step|glb|stl|3mf)|drawing\.(pdf|dxf)|bom\.csv)$/.test(save)) return;
    if (current?.version!==generation) return vscode.window.showWarningMessage("Tunggu sampai model terbaru berhasil dibuat.");
    try {
      const bytes=await fs.readFile(path.join(current.dir,save));
      const base=path.parse(uri.fsPath);
      const dest=await vscode.window.showSaveDialog({defaultUri:vscode.Uri.file(path.join(base.dir,base.name+"-export"+path.extname(save)))});
      if (dest) await vscode.workspace.fs.writeFile(dest,bytes);
    } catch(e) { vscode.window.showErrorMessage(e.message); }
  });
  return refresh().then(()=>current ? Promise.race([rendered,new Promise(resolve=>setTimeout(()=>resolve(false),15000))]) : false);
}
exports.activate=context=>context.subscriptions.push(vscode.commands.registerCommand("rekacad.preview",preview));
