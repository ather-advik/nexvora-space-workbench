import './style.css';
const base=process.env.NEXT_PUBLIC_BASE_PATH??'';
export const metadata={title:'NEXVORA Space Workbench',description:'Reproducible space-science engineering workbench with browser-local offline Python execution.',manifest:`${base}/manifest.webmanifest`,appleWebApp:{capable:true,title:'NEXVORA'}};
export const viewport={themeColor:'#0b1116'};
export default function Layout({children}:{children:React.ReactNode}){return <html lang="en"><body>{children}</body></html>}
