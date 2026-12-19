# Colab: lay the UI over the rendered shots, frame by frame. Usage: python composite.py <bundle_dir> <frames_dir> <out_dir> <width> <step> <fps> <t_end>
import sys, os, asyncio
from playwright.async_api import async_playwright
bundle,frames,out,res,step,fps,tend=sys.argv[1],sys.argv[2],sys.argv[3],sys.argv[4],int(sys.argv[5]),float(sys.argv[6]),float(sys.argv[7])
os.makedirs(out,exist_ok=True)
async def main():
    async with async_playwright() as p:
        b=await p.chromium.launch(args=['--allow-file-access-from-files'])
        pg=await b.new_page(viewport={'width':1920,'height':1080})
        await pg.goto('file://'+os.path.abspath(bundle)+'/ui/overlay_v2.html')
        await pg.evaluate("([root,res,step])=>{ROOT=root;RES=res;window.STEP=step;}",['file://'+os.path.abspath(frames),res,step])
        await pg.evaluate("document.fonts.ready.then(()=>1)")
        n=int(round(tend*fps))
        for i in range(n):
            f=f"{out}/f_{i:05d}.jpg"
            if os.path.exists(f): continue
            await pg.evaluate("t=>window.render(t)",i/fps)
            await pg.screenshot(path=f,type='jpeg',quality=95)
            if i%240==0: print(i,'/',n,flush=True)
        await b.close()
asyncio.run(main())
