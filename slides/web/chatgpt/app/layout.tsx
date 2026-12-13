export const metadata = {title:'Telestrator Slides',description:'Talk while Tom illustrates your ideas.'}
export default function Layout({children}:{children:React.ReactNode}) {
  return <html lang="en"><body style={{margin:0,background:'#101820',color:'white'}}>{children}</body></html>
}
