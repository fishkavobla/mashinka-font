// Run with Playwright available on NODE_PATH. Only the local specimen is used.
const {chromium} = require('playwright')
const {pathToFileURL} = require('node:url')
const path = require('node:path')
const assert = require('node:assert/strict')

async function proofs() {
  const browser = await chromium.launch({executablePath:process.env.CHROMIUM || '/usr/bin/chromium'})
  try {
    const page = await browser.newPage({viewport:{width:1360,height:960}})
    await page.route(/^https?:/, route=>route.abort())
    await page.goto(pathToFileURL(path.resolve(__dirname,'../specimen.html')).href)
    assert.equal(await page.evaluate(async () => (await Promise.all([...document.fonts].map(f=>f.load()))).length),20)
    for (let i=0;i<10;i++) {
      await page.selectOption('#model',{index:i})
      await page.click('#reading')
      assert.equal(await page.inputValue('#size'),String(await page.evaluate(i=>families[i].recommendedPt,i)))
      await page.click('#original')
      assert.equal(await page.inputValue('#size'),'12')
      await page.click('#all')
      assert.equal(await page.innerText('#missing'),'')
      await page.click('#repeats')
      await page.click('#reset')
    }
    await page.fill('#text','Ж🐦')
    assert.match(await page.innerText('#missing'),/🐦/)
    await page.click('#reset')
    await page.selectOption('#model',{index:0})
    await page.click('#reading')
    for (const width of [375,1360]) {
      await page.setViewportSize({width,height:960})
      assert(await page.evaluate(()=>document.documentElement.scrollWidth<=innerWidth))
      if (process.env.PROOF_DIR) await page.screenshot({path:path.join(process.env.PROOF_DIR,'proof-'+width+'.png'),fullPage:true})
    }
    await page.evaluate(()=>{
      document.querySelector('style').remove()
      const style=document.createElement('style')
      style.textContent=`
        @page{size:A4 portrait;margin:0}
        *{box-sizing:border-box}
        body{margin:0;color:#242422;font:10pt Arial,sans-serif}
        section{position:relative;width:210mm;height:296mm;padding:13mm 14mm 11mm;break-after:page}
        section:last-child{break-after:auto}
        header,footer,h2,.note{display:flex;justify-content:space-between;align-items:baseline}
        header{border-top:3px solid;padding:3mm 0;text-transform:uppercase;letter-spacing:1.2pt;font:bold 9pt monospace}
        h1{font:normal 30pt/1.1 Georgia,serif;letter-spacing:-.7pt;margin:3mm 0}
        h2{border-top:1px solid #999;font:normal 12pt Arial;margin:7mm 0 2mm;padding-top:3mm}
        strong{font: bold 9pt monospace;color:#a7331d;letter-spacing:.6pt}
        .note,footer{color:#5d5c56;font:9pt Arial}
        footer{position:absolute;bottom:11mm;left:14mm;right:14mm;border-top:1px solid #ccc;padding-top:3mm}
        .line{display:flex;align-items:baseline;line-height:1.48}
        .line small{width:18mm;color:#777;font:9pt Arial}
        .text{white-space:pre;font-synthesis:none;font-feature-settings:"calt" 1}
        .sample{line-height:1.48;margin:3mm 0}
        .grid{margin-top:5mm;display:grid;grid-template-columns:repeat(4,1fr);grid-auto-flow:column;grid-template-rows:repeat(23,9.5mm);column-gap:2mm}
        .cell{display:flex;align-items:center;padding:0 1mm;border-top:.4pt solid #ddd}
        .cell small{color:#666;font:8pt monospace;width:10mm}
        .cell span:nth-child(2){color:#9e3320;width:8mm}
      `
      document.head.append(style)
    })
    for (const atlas of [false,true]) {
      const expected=await page.evaluate(atlas=>{
        document.body.replaceChildren()
        const add=(parent,tag,text='',cls='')=>{
          const el=document.createElement(tag);el.className=cls;el.textContent=text;parent.append(el);return el
        }
        const text=(parent,value,name,pt)=>{
          if (!name.startsWith('Mashinka ') || !pt) throw Error('Missing family or size')
          const el=add(parent,'span',value,'text')
          el.style.fontFamily='"'+name+'"'
          el.style.fontSize=pt+'pt'
          return el
        }
        let count=0
        for(const [index,f] of families.entries()){
          const ru=f.characters.includes('Я')
          const list=[...f.characters]
          const pages=atlas?Math.ceil(list.length/92):1
          const group=Math.ceil(list.length/pages)
          for(let part=0;part<pages;part++){
            count++
            const section=add(document.body,'section')
            const head=add(section,'header')
            add(head,'div','Mashinka   /   '+String(index+1).padStart(2,'0'))
            add(head,'strong',atlas?'Таблица знаков   '+(part+1)+' / '+pages:'Digital   +   Print')
            add(section,'h1',f.label)
            const note=add(section,'div','','note')
            add(note,'div',atlas?'Код Unicode · один чистый контур · четыре оттиска':'При 12 пт шаг каретки '+Number(f.pitchMm.toFixed(3)).toLocaleString('ru')+' мм')
            add(note,'div',atlas?'Всего знаков — '+list.length:'Для чтения — '+f.recommendedPt+' пт')
            if(atlas){
              const grid=add(section,'div','','grid')
              grid.style.gridTemplateRows='repeat('+Math.ceil(group/4)+', '+Math.min(14,215/Math.ceil(group/4))+'mm)'
              for(const c of list.slice(part*group,(part+1)*group)){
                const cell=add(grid,'div','','cell')
                add(cell,'small',c.codePointAt(0).toString(16).padStart(4,'0').toUpperCase())
                const pt=Math.min(19,Math.floor(23*12/4/f.pitchMm))
                text(cell,c,f.digital,pt)
                text(cell,c.repeat(4),f.print,pt)
              }
            }else{
              for(const name of [f.digital,f.print]){
                const heading=add(section,'h2')
                add(heading,'div',name)
                add(heading,'strong',name===f.digital?'01  /  КОНТУР':'02  /  ОТТИСК')
                text(add(section,'div'),ru?'Ещё одно письмо':'One more letter',name,31)
                const sample=add(section,'div','','sample')
                text(sample,f.sample,name,f.recommendedPt)
                for(const size of [12,14,16]){
                  const line=add(section,'div','','line')
                  add(line,'small',size+' пт')
                  text(line,ru?'Съёмка. Шрифт. 0123456789':'Office. Type. 0123456789',name,size)
                }
              }
            }
            const footer=add(section,'footer')
            add(footer,'div',atlas?'Оттиски показаны с контекстными заменами OpenType.':'Печатайте в масштабе 100 %. Образец набран кеглем для чтения.')
            add(footer,'div','1.2   /   '+String(count).padStart(2,'0'))
          }
        }
        return count
      },atlas)
      await page.emulateMedia({media:'print'})
      const issues=await page.evaluate(async()=>{
        await document.fonts.ready
        return [...document.querySelectorAll('section')].filter(s=>{
          const footer=s.querySelector('footer').getBoundingClientRect()
          return [...s.querySelectorAll('.text')].some(t=>{
            const b=t.getBoundingClientRect()
            return b.right>footer.right+1 || b.bottom>footer.top || (t.closest('.cell') && b.right>t.closest('.cell').getBoundingClientRect().right)
          })
        }).map(s=>s.querySelector('h1').innerText)
      })
      assert.deepEqual(issues,[])
      const filename=atlas?'Glyphs.pdf':'Mashinka.pdf'
      await page.pdf({path:path.join(__dirname,'../docs',filename),preferCSSPageSize:true,printBackground:true})
      console.log(filename,expected)
    }
  } finally {await browser.close()}
}
proofs().catch(err=>{console.error(err);process.exitCode=1})
