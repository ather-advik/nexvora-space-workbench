import { cp, mkdir, readdir, writeFile } from 'node:fs/promises';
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
console.log(`Copied ${files.length} Python scientific modules to public/; Pyodide assets are version-pinned to jsDelivr.`);
