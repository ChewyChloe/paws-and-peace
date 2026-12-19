// usage: node render_video.js <outdir> <fps> <res> <step> [t0 t1] [--only t1,t2,...]
const { chromium } = require('playwright');
const fs=require('fs');
const [,,out,fpsS,res,stepS,t0S,t1S]=process.argv;
const only=(process.argv.find(a=>a.startsWith('--only='))||'').replace('--only=','');
(async()=>{
  fs.mkdirSync(out,{recursive:true});
  const b=await chromium.launch(); const p=await b.newPage({viewport:{width:1920,height:1080}});
  await p.goto('file:///home/user/ccp-demo/video/ui/'+(process.env.OVERLAY||'overlay.html'));
  await p.evaluate(([res,step])=>{ROOT='file:///home/user/ccp-demo/video';RES=res;window.STEP=step;},[res,parseInt(stepS)]);
  await p.evaluate(()=>document.fonts.ready);
  const fps=parseFloat(fpsS);
  const times= only? only.split(',').map(Number) : (()=>{const a=[];const t0=parseFloat(t0S||0),t1=parseFloat(t1S||180);for(let i=Math.round(t0*fps);i<Math.round(t1*fps);i++)a.push(i/fps);return a})();
  let k=0;
  for(const t of times){
    await p.evaluate(t=>window.render(t),t);
    const name= only? `t_${t}.jpg` : `f_${String(Math.round(t*fps)).padStart(5,'0')}.jpg`;
    await p.screenshot({path:`${out}/${name}`,type:'jpeg',quality:95});
    if(++k%240==0) console.log(k,'/',times.length);
  }
  await b.close();
})();
