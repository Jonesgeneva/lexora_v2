// Browser end-to-end smoke test. Needs: backend running on :8000 serving the built frontend, and `npm i -D playwright`.
// Run:  node e2e/smoke.cjs   (set BASE=http://localhost:5173 to test the dev server)
const { chromium } = require('playwright')
const BASE = process.env.BASE || 'http://localhost:8000'
const results = []
const check = (name, ok, extra = '') => { results.push(ok); console.log(`${ok ? 'PASS' : 'FAIL'}  ${name} ${extra}`) }

;(async () => {
  const b = await chromium.launch()
  const errors = []
  const p = await (await b.newContext({ viewport: { width: 1360, height: 900 } })).newPage()
  p.on('pageerror', (e) => errors.push(e.message))
  p.on('console', (m) => m.type() === 'error' && !/ERR_TUNNEL|fonts\.g|Failed to load resource/.test(m.text()) && errors.push(m.text()))
  const text = (s) => p.locator(`text=${s}`).first()

  await p.goto(BASE + '/'); await p.waitForSelector('text=law sections')
  check('home: hero preview card visible', await text('NI 138.').isVisible())
  check('home: live stats', (await p.textContent('dl')).includes('84'))

  await p.goto(BASE + '/ask'); await p.fill('#q', 'What is the punishment for cheating under section 420?'); await p.keyboard.press('Enter')
  await p.waitForSelector('text=Sources')
  check('ask: exact section answer', (await p.textContent('main')).includes('Up to 7 years and fine'))
  await p.fill('#q', 'and who can file a cheque complaint?'); await p.keyboard.press('Enter'); await p.waitForTimeout(800)
  await p.fill('#q', 'best pizza recipe'); await p.keyboard.press('Enter'); await p.waitForSelector('text=could not find')
  check('ask: out-of-scope handled', true)
  await p.reload(); check('ask: chat survives reload', await text('best pizza recipe').isVisible())

  await p.goto(BASE + '/laws'); await p.waitForSelector('text=sections')
  await p.fill('input[aria-label="Search sections"]', 'section 498A'); await p.waitForTimeout(600)
  check('laws: section search', await text('husband or relative').count() > 0 || (await p.textContent('main')).includes('cruelty'))
  await p.click('button:has-text("498A")'); await p.waitForSelector('text=Easy meaning')
  check('laws: sheet shows BNS code', (await p.textContent('[role=dialog]')).includes('BNS s.85'))
  await p.keyboard.press('Escape'); check('laws: Esc closes sheet', (await p.locator('[role=dialog]').count()) === 0)
  await p.click('button[role=tab]:has-text("Glossary")'); await p.fill('input[aria-label="Search glossary"]', 'bail'); await p.waitForTimeout(500)
  check('glossary: search', (await p.textContent('dl')).toLowerCase().includes('bail'))

  await p.goto(BASE + '/documents')
  await p.setInputFiles('input[type=file]', { name: 'tenancy.txt', mimeType: 'text/plain', buffer: Buffer.from('RENTAL AGREEMENT\nThis Rental Agreement is made on 01-01-2024 between:\nLandlord: Mr. Ramesh\nTenant: Ms. Priya\nProperty: Residential house at Anna Nagar, Chennai.\n1. The monthly rent shall be Rs. 15,000 payable on or before the 5th of every month.\n2. The tenant shall not sublet the premises without written consent.\n3. Either party may terminate the agreement by giving one month prior notice.\n4. The landlord may forfeit the security deposit without any notice.') })
  await p.click('text=Analyse document'); await p.waitForSelector('text=Missing clauses')
  const doc = await p.textContent('main')
  check('docs: upload + type detection', doc.includes('Rental / Lease Agreement'))
  check('docs: risky wording flagged', doc.includes('Forfeiture'))
  check('docs: summary keeps "Rs. 15,000"', !/shall be Rs\.\s*(The|$)/.test(doc))

  await p.goto(BASE + '/insight'); await p.click('button:has-text("Theft case")'); await p.click('text=Assess my case')
  await p.waitForSelector('text=What helps')
  check('insight: result rendered', (await p.textContent('main')).includes('Suggested next steps'))
  await p.click('input[value=defendant]', { force: true }); await p.click('text=Assess my case'); await p.waitForTimeout(800)
  check('insight: defendant view is weaker', (await p.textContent('main')).includes('Weak position'))

  await p.goto(BASE + '/about'); check('about: architecture visible', await text('System architecture').isVisible())

  const m = await (await b.newContext({ viewport: { width: 390, height: 800 } })).newPage()
  for (const path of ['/', '/ask', '/laws', '/documents', '/insight', '/about']) {
    await m.goto(BASE + path); await m.waitForTimeout(500)
    check(`mobile ${path}: no horizontal scroll`, !(await m.evaluate(() => document.documentElement.scrollWidth > innerWidth)))
  }
  check('no JS errors', errors.length === 0, errors.join(' | '))
  await b.close()
  console.log(`\n${results.filter(Boolean).length}/${results.length} passed`)
  process.exit(results.every(Boolean) ? 0 : 1)
})().catch((e) => { console.error(e); process.exit(1) })
