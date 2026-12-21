const { chromium, firefox, webkit } = require('playwright')
const { pathToFileURL } = require('node:url')
const fs = require('node:fs/promises')
const path = require('node:path')
const assert = require('node:assert/strict')
const root = path.resolve(process.argv[2] || '.')
const failures = []
async function run(engine) {
  const name = engine.name()
  const options = engine === chromium && process.env.CHROMIUM ? {executablePath:process.env.CHROMIUM} : {}
  const browser = await engine.launch(options)
  console.log(name,browser.version())
  try {
    for(const mode of ['file','web']){
      const page = await browser.newPage({viewport:{width:950,height:700}})
      try {
        const errors = []
        page.on('pageerror', e => errors.push(e.message))
        page.on('requestfailed', r => errors.push(r.url()+' '+r.failure().errorText))
        await page.route(/^https?:/, async route=>{
          const {hostname,pathname}=new URL(route.request().url())
          if(hostname!=='type.test' || !/^\/(?:specimen\.html|web\/[\w.-]+\.(?:css|js|woff2))$/.test(pathname)){
            await route.abort()
          } else {
            const type = {'.html':'text/html; charset=utf-8','.js':'application/javascript','.css':'text/css','.woff2':'font/woff2'}[path.extname(pathname)]
            await route.fulfill({path:path.join(root,pathname),contentType:type})
          }
        })
        await page.goto(mode==='file'?pathToFileURL(path.join(root,'specimen.html')).href:'https://type.test/specimen.html')
        const fonts = await page.evaluate(async () => {
          const loaded = await Promise.allSettled([...document.fonts].map(face=>face.load()))
          return {ok:loaded.filter(v=>v.status==='fulfilled').length,total:loaded.length,models:window.families?.length}
        })
        assert.deepEqual(fonts,{ok:20,total:20,models:10},JSON.stringify({fonts,errors}))
        for(let i=0;i<10;i++){
          await page.selectOption('#model',{index:i})
          await page.click('#all')
          assert.equal(await page.textContent('#missing'),'')
          assert.equal(await page.textContent('#status'),'')
          await page.click('#reset')
        }
        for(const width of [375,1280]){
          await page.setViewportSize({width,height:800})
          assert.equal(await page.evaluate(()=>document.documentElement.scrollWidth<=innerWidth),true)
        }
        await page.setViewportSize({width:950,height:700})
        await page.evaluate(()=>{
          document.body.replaceChildren()
          document.body.style.cssText='padding:0;margin:0;background:white;'
          for(const [i,f] of families.entries()){
            const ru = f.characters.includes('Я')
            const line= ru ? 'мама оооо ЖЖЖЖ 2222' : 'mama oooo WWWW 2222'
            for (const style of ['digital','print']){
              const d=document.createElement('div')
              d.id=style+i
              d.style.cssText='width:945px;height:80px;color:black;overflow:hidden;font:56px/80px "'+f[style]+'";font-feature-settings:"calt" 1;white-space:nowrap;'
              d.textContent=line
              document.body.append(d)
            }
          }
        })
        const captures=[]
        for (const calt of [1,0]){
          await page.evaluate(calt=>document.querySelectorAll('div').forEach(div=>div.style.fontFeatureSettings='"calt" '+calt),calt)
          await page.evaluate(()=>document.fonts.ready)
          const png=await page.screenshot({fullPage:true})
          captures.push(png)
          if(process.env.QA_DIR)await fs.writeFile(path.join(process.env.QA_DIR,name+'-'+mode+'-'+calt+'.png'),png)
        }
        assert(!captures[0].equals(captures[1]))
        assert.deepEqual(errors,[])
        console.log(name, mode, 'OK')
      }catch(e){failures.push([name,mode,e.message.slice(0,600)]);}finally{await page.close()}
    }
  }finally{await browser.close()}
}
;(async()=>{
  for(const engine of [firefox,webkit,chromium]){
    if(process.env.ENGINE && process.env.ENGINE!==engine.name())continue
    try{await run(engine)}catch(e){failures.push([engine.name(),e.message.slice(0,600)])}
  }
  if(failures.length){console.error(failures); process.exitCode=1}
})()
