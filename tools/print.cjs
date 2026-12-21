// Run from the distribution root with Playwright available on NODE_PATH.
// This proof uses only the local WOFF2 files and the specimen's family list.
const assert = require('node:assert/strict')
const path = require('node:path')
const { pathToFileURL } = require('node:url')
const { chromium } = require('playwright')

async function printTests() {
  const browser = await chromium.launch({executablePath: process.env.CHROMIUM || '/usr/bin/chromium'})
  try {
    const page = await browser.newPage()
    await page.route(/^https?:/, route => route.abort())
    await page.emulateMedia({media:'print'})
    await page.goto(pathToFileURL(path.resolve('specimen.html')).href)
    await page.evaluate(async () => {
      await Promise.all([...document.fonts].map(font => font.load()))
      document.title = 'Mashinka · Контроль печати / Print tests'
      document.body.replaceChildren()
      for (const style of document.querySelectorAll('style')) style.remove()
    })
    await page.addStyleTag({content: `
      @page {size:A4 portrait;margin:0}
      * {box-sizing:border-box}
      body {margin:0;color:#171715;font:9pt/1.35 Arial,sans-serif}
      section {position:relative;width:210mm;height:296mm;padding:12mm 14mm 10mm;break-after:page}
      section:last-child {break-after:auto}
      header, .caption, footer, .intro {display:flex;justify-content:space-between;align-items:baseline}
      header {border-top:2pt solid;padding-top:3mm}
      header, .label, .pair b {text-transform:uppercase;letter-spacing:1pt;font:bold 9pt monospace}
      strong, .label, .pair b {color:#96331f}
      h1 {margin:4mm 0 5mm;font:normal 27pt/1.15 Georgia,serif;letter-spacing:-.7pt}
      .pair {display:grid;grid-template-columns:16mm 83mm 83mm;align-items:baseline}
      .caption {padding-bottom:2mm}
      .heading {border-bottom:1pt solid #262624;padding-bottom:2mm;font:10pt Arial,sans-serif}
      .sample {border-bottom:.35pt solid #c6c6bf;align-items:center;padding:1.55mm 0;min-height:9mm}
      .sample b {font-weight:normal;letter-spacing:0}
      .ink {width:fit-content;font-synthesis:none;font-kerning:none;font-feature-settings:"calt" 1;line-height:1.31;white-space:pre;color:black}
      .size12 {background:#f4f2ee;print-color-adjust:exact}
      .pitch {margin-top:5mm}
      .marks {border-bottom:.5pt solid #777;position:relative;height:9mm}
      .marks::before, .marks::after {content:"";position:absolute;bottom:0;height:2mm;border-left:.5pt solid #96331f}
      .marks::before {left:0}
      .marks::after {right:0}
      .calibration {position:absolute;bottom:20mm;left:14mm;right:14mm;border-top:1pt solid;padding-top:3mm}
      .calibration p {margin:0}
      .calibration svg {display:block;width:100mm;height:7mm;overflow:visible}
      .scale {margin-top:2mm;display:flex;justify-content:space-between;align-items:center}
      footer {position:absolute;left:14mm;right:14mm;bottom:10mm;color:#575751;font:8.5pt Arial}
    `})
    const counts = await page.evaluate(async () => {
      const add = (parent, tag, value='', cls='') => {
        const node = document.createElement(tag)
        node.className = cls
        node.textContent = value
        parent.append(node)
        return node
      }
      const samples = [
        [9,  'Утром я нашёл письмо в ящике.', 'I found a letter in the box.'],
        [10, '«Прочти ещё раз», — пишу я.', '“Read it again,” I wrote.'],
        [11, 'Ж Щ Ш Ы Й Ё Ъ Ь  /  щ ш ж', 'I L Q G M W  –  i l q g w'],
        [12, '0123456789  00 11 33 88', '0123456789  00 11 33 88'],
        [14, 'Въезд, съёмка, подъём', 'Office, coffee, book'],
        [16, 'Ёж, шёлк, щука…', 'Ink, type, paper…'],
        [18, 'Аа Оо Нн 88 00', 'Aa Oo Hh 88 00'],
        [24, 'Май 1965', 'May 1965'],
        [36, 'Шрифт', 'Type'],
        [48, 'Эхо!', 'Echo!'],
        [72, 'оооо', 'oooo'],
      ]
      const ink = (parent, font, pt, content, cls='') => {
        const node = add(parent,'div',content,'ink '+cls)
        node.style.fontFamily = '"'+font+'"'
        node.style.fontSize = pt+'pt'
        return node
      }
      for (const [i,f] of families.entries()) {
        const section = add(document.body,'section')
        const head = add(section,'header')
        add(head,'div','Mashinka   /   '+String(i+1).padStart(2,'0'))
        add(head,'strong','Контроль печати   /   Print test')
        const intro = add(section,'div','','intro')
        add(intro,'h1',f.label)
        add(intro,'div','A4   /   100 %','label')
        const heading = add(section,'div','','pair heading')
        add(heading,'b','пт/pt')
        for (const name of [f.digital, f.print]) add(heading,'div',name)
        const russian = f.characters.includes('Я')
        for (const [pt,ru,en] of samples) {
          const content = russian ? ru : en
          for (const c of content) {
            if (c!==' ' && !f.characters.includes(c)) throw Error('Missing '+c+' in '+f.label)
          }
          const row = add(section,'div','','pair sample size'+pt)
          add(row,'b',String(pt))
          for (const name of [f.digital, f.print]) ink(row,name,pt,content)
        }
        const pitch = add(section,'div','','pitch')
        const caption = add(pitch,'div','','caption')
        add(caption,'div','10 знаков при 12 пт   /   10 characters at 12 pt','label')
        add(caption,'div',Number((10*f.pitchMm).toFixed(2))+' mm')
        const line = add(pitch,'div','','pair')
        add(line,'div')
        for (const name of [f.digital, f.print]) {
          const marks = add(line,'div','','marks')
          marks.style.width = 10*f.pitchMm+'mm'
          ink(marks,name,12,'0123456789')
        }
        const block = add(section,'div','','calibration')
        const scaleTitle = add(block,'div','','caption')
        add(scaleTitle,'div','Проверьте линейкой   /   Check with a ruler','label')
        add(scaleTitle,'div','0 — 100 mm')
        const scale = add(block,'div','','scale')
        const ticks = Array.from({length:101},(_,i) => 'M'+i+' 6.5v-'+(i%10===0?6:i%5===0?3.5:1.65)).join('')
        const holder = add(scale,'div')
        holder.innerHTML = '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 100 7"><path d="M0 6.5h100'+ticks+'" fill="none" stroke="#111" stroke-width=".18"/></svg>'
        const note = add(scale,'div')
        add(note,'p','Печатайте без подгонки к листу.')
        add(note,'p','Use actual size. Turn off fit to page.')
        const foot = add(section,'footer')
        add(foot,'span','ivuk.su/mashinka')
        add(foot,'span','Принтер, бумага, дата   /   Printer, paper, date   _____________________________________')
      }
      await document.fonts.ready
      const mm = 96/25.4
      for (const sheet of document.querySelectorAll('section')) {
        const label = sheet.querySelector('h1').textContent
        for (const row of sheet.querySelectorAll('.sample')) {
          const [a,b] = [...row.querySelectorAll('.ink')].map(e=>e.getBoundingClientRect())
          if (a.right>b.left-1*mm || b.right>row.getBoundingClientRect().right || Math.abs(a.width-b.width)>.5)
            throw Error('Unexpected width on '+label+' at '+row.firstChild.textContent+' pt')
        }
        for (const marks of sheet.querySelectorAll('.marks')) {
          const delta = marks.firstChild.getBoundingClientRect().width - marks.getBoundingClientRect().width
          if (Math.abs(delta)>.15*mm) throw Error('Pitch mismatch on '+label+' by '+delta/mm+' mm')
        }
        const gap = sheet.querySelector('.calibration').getBoundingClientRect().top - sheet.querySelector('.pitch').getBoundingClientRect().bottom
        if (gap<3*mm) throw Error('Insufficient clearance on '+label)
      }
      return [document.fonts.size, document.querySelectorAll('section').length, document.querySelectorAll('.sample .ink').length]
    })
    assert.deepEqual(counts,[20,10,220])
    await page.pdf({path:'docs/Print-Tests.pdf',preferCSSPageSize:true,printBackground:true})
    console.log('Print-Tests.pdf',counts[1],'A4 sheets,',counts[2],'samples')
  } finally { await browser.close() }
}
printTests().catch(error=>{console.error(error);process.exitCode=1})
