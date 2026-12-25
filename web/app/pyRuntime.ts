'use client';
type Pyodide={loadPackage:(name:string)=>Promise<unknown>;FS:{mkdirTree:(path:string)=>void;writeFile:(path:string,data:string)=>void};runPythonAsync:(code:string)=>Promise<unknown>};
declare global { interface Window { loadPyodide?:(opts:{indexURL:string})=>Promise<Pyodide>; __nexvoraPy?:Promise<Pyodide>; } }
declare global { interface Window { __nexvoraPy?:Promise<Pyodide>; } }
export async function python(code:string):Promise<unknown>{
  const base=process.env.NEXT_PUBLIC_BASE_PATH??'';
  const runtime=`${base}/pyodide/`;
  if(!window.__nexvoraPy){
    window.__nexvoraPy=new Promise<Pyodide>((resolve,reject)=>{
      const ready=()=>{if(!window.loadPyodide){reject(new Error('Local Pyodide loader did not register'));return}window.loadPyodide({indexURL:runtime}).then(resolve,reject)};
      const existing=document.querySelector<HTMLScriptElement>('script[data-nexvora-pyodide]');
      if(existing){if(window.loadPyodide)ready();else{existing.addEventListener('load',ready,{once:true});existing.addEventListener('error',()=>reject(new Error('Pinned Pyodide runtime could not be loaded')),{once:true})}return}
      const s=document.createElement('script');s.src=`${runtime}pyodide.js`;s.dataset.nexvoraPyodide='true';s.onload=ready;s.onerror=()=>reject(new Error('Offline Python assets are not cached yet. Reconnect once and reload this workbench.'));document.head.appendChild(s);
    }).then(async py=>{
      try{await py.loadPackage('numpy')}catch(e){throw new Error(`Could not load the local NumPy wheel: ${e instanceof Error?e.message:String(e)}`)}
      py.FS.mkdirTree('/home/py/nexvora_space');
      const manifest=await fetch(`${base}/python/manifest.json`).then(r=>{if(!r.ok)throw new Error('Python engine assets missing from static export');return r.json() as Promise<{modules:string[]}>});
      for(const f of manifest.modules){const r=await fetch(`${base}/python/nexvora_space/${f}`);if(!r.ok)throw new Error(`Could not load engine module ${f}`);py.FS.writeFile(`/home/py/nexvora_space/${f}`,await r.text())}
      await py.runPythonAsync("import sys; sys.path.insert(0, '/home/py')"); return py;
    });
  }
  const py=await window.__nexvoraPy; const raw=await py.runPythonAsync(code);
  if(raw&&typeof raw==='object'&&'toJs' in raw){const proxy=raw as {toJs:()=>unknown;destroy?:()=>void};const value=proxy.toJs();proxy.destroy?.();return value}
  return raw;
}
