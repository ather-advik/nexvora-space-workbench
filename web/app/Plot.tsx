'use client';
import dynamic from 'next/dynamic';
const Plotly=dynamic(()=>import('react-plotly.js'),{ssr:false,loading:()=> <div className="chartLoading">Loading Plotly scientific chart…</div>});
export default function Plot({data,layout}:{data:unknown[];layout:Record<string,unknown>}){return <Plotly data={data as never} layout={{...layout,autosize:true,paper_bgcolor:'#101820',plot_bgcolor:'#101820',font:{family:'ui-monospace, monospace',color:'#aab8c6',size:11},margin:{l:48,r:18,t:26,b:42},xaxis:{gridcolor:'#273440',zerolinecolor:'#273440'},yaxis:{gridcolor:'#273440',zerolinecolor:'#273440'}} as never} config={{responsive:true,displaylogo:false,modeBarButtonsToRemove:['lasso2d','select2d']}} style={{width:'100%',height:'310px'}}/>}
