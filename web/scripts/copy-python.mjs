import { cp, mkdir, readdir, readFile, writeFile, access } from 'node:fs/promises';
import { createHash } from 'node:crypto';
import path from 'node:path';
import { fileURLToPath } from 'node:url';
const here=path.dirname(fileURLToPath(import.meta.url));
const root=path.resolve(here,'..');
const engine=path.resolve(root,'..','engine','nexvora_space');
const publicDir=path.join(root,'public');
const pyDir=path.join(publicDir,'python','nexvora_space');
await mkdir(pyDir,{recursive:true});
for (const name of await readdir(engine)) if(name.endsWith('.py')) await cp(path.join(engine,name),path.join(pyDir,name));
// Preserve the exact engine version and hash list for the browser runtime.
const files=(await readdir(pyDir)).filter(n=>n.endsWith('.py')).sort();
await writeFile(path.join(publicDir,'python','manifest.json'),JSON.stringify({source:'../engine/nexvora_space',modules:files},null,2));

// Ship the pinned, unmodified Pyodide core and the exact NumPy wheel referenced
// by its lockfile. This keeps browser calculations on the same origin and lets
// the service worker cache every runtime asset for real offline reuse.
const pyodideVersion='314.0.8';
const pyodideDir=path.resolve(root,'node_modules','pyodide');
const localPyodide=path.join(publicDir,'pyodide');
await mkdir(localPyodide,{recursive:true});
const coreFiles=['pyodide.js','pyodide.asm.mjs','pyodide.asm.wasm','pyodide.mjs','python_stdlib.zip','pyodide-lock.json'];
const fileHashes={};
const hash=buf=>createHash('sha256').update(buf).digest('hex');
for(const name of coreFiles){
  const src=path.join(pyodideDir,name); const dest=path.join(localPyodide,name);
  const data=await readFile(src); await cp(src,dest); fileHashes[name]=hash(data);
}
const lock=JSON.parse(await readFile(path.join(pyodideDir,'pyodide-lock.json'),'utf8'));
const resolved=new Set();
function resolvePackage(name){
  if(resolved.has(name)) return;
  const pkg=lock.packages[name];
  if(!pkg) throw new Error(`Pyodide lockfile lacks required package ${name}`);
  resolved.add(name);
  for(const dep of pkg.depends??[]) resolvePackage(dep);
}
resolvePackage('numpy');
for(const name of resolved){
  const pkg=lock.packages[name];
  if(!pkg.file_name) continue;
  const dest=path.join(localPyodide,pkg.file_name);
  let data;
  try { await access(dest); data=await readFile(dest); }
  catch {
    const response=await fetch(`https://cdn.jsdelivr.net/pyodide/v${pyodideVersion}/full/${pkg.file_name}`);
    if(!response.ok) throw new Error(`Unable to fetch locked Pyodide wheel ${pkg.file_name}: HTTP ${response.status}`);
    data=Buffer.from(await response.arrayBuffer());
  }
  const digest=hash(data);
  if(digest!==pkg.sha256) throw new Error(`SHA-256 mismatch for Pyodide wheel ${pkg.file_name}`);
  await writeFile(dest,data);
  fileHashes[pkg.file_name]=digest;
}
const runtimeManifest={version:pyodideVersion,license:'MPL-2.0',packages:[...resolved],files:fileHashes};
await writeFile(path.join(localPyodide,'asset-manifest.json'),JSON.stringify(runtimeManifest,null,2));
console.log(`Copied ${files.length} engine modules and ${Object.keys(fileHashes).length} checksum-verified local Pyodide assets.`);
