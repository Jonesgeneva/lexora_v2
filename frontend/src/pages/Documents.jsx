import { useEffect, useRef, useState } from 'react'
import { AlertTriangle, CheckCircle2, ChevronDown, FileText, Upload, XCircle } from 'lucide-react'
import { api } from '../api.js'
import { ActBadge, Disclaimer, ErrorBox, PageHeader, Pill, Spinner } from '../components/UI.jsx'
import SectionModal from '../components/SectionModal.jsx'

const TYPES = [
  ['', 'Auto-detect'], ['rental_agreement', 'Rental agreement'], ['employment_contract', 'Employment contract'],
  ['nda', 'NDA'], ['legal_notice', 'Legal notice'], ['fir', 'FIR / complaint'], ['sale_agreement', 'Sale agreement'], ['general', 'General agreement'],
]

function Ring({ value }) {
  const color = value >= 75 ? '#2F7D5B' : value >= 50 ? '#C4881C' : '#B54A3C'
  return (
    <div className="relative h-28 w-28 shrink-0" role="img" aria-label={`Clause coverage ${value} percent`}>
      <svg viewBox="0 0 36 36" className="h-full w-full -rotate-90">
        <circle cx="18" cy="18" r="15.9" fill="none" stroke="#0E1B2C14" strokeWidth="3.2" />
        <circle cx="18" cy="18" r="15.9" fill="none" stroke={color} strokeWidth="3.2" strokeLinecap="round" pathLength="100" strokeDasharray={`${value} 100`} />
      </svg>
      <div className="absolute inset-0 flex flex-col items-center justify-center">
        <span className="font-serif text-2xl font-semibold">{value}%</span>
        <span className="text-[10px] uppercase tracking-wider text-ink-500">coverage</span>
      </div>
    </div>
  )
}

function Block({ title, count, children }) {
  return (
    <section className="card rise p-5 sm:p-6">
      <h3 className="mb-4 flex items-center gap-2 text-lg font-semibold">{title}{count != null && <span className="rounded-full bg-ink/5 px-2 py-0.5 font-sans text-xs font-medium text-ink-500">{count}</span>}</h3>
      {children}
    </section>
  )
}

function Results({ r, onOpenLaw }) {
  const [showClauses, setShowClauses] = useState(false)
  const facts = r.key_facts
  return (
    <div className="space-y-5" aria-live="polite">
      <div className="card rise flex flex-col gap-5 p-5 sm:flex-row sm:items-center sm:p-6">
        <Ring value={r.coverage_score} />
        <div className="min-w-0 flex-1">
          <p className="label">Detected document</p>
          <h2 className="text-2xl font-semibold">{r.doc_type_label}</h2>
          <p className="mt-1 text-sm text-ink-500">{r.word_count} words. {r.clauses_found.length} of {r.clauses_found.length + r.clauses_missing.length} expected clauses found, {r.risks.length} risk flag{r.risks.length === 1 ? '' : 's'}.</p>
          <p className="mt-3 text-sm leading-relaxed">{r.summary}</p>
        </div>
      </div>

      {(facts.parties.length + facts.dates.length + facts.amounts.length + facts.durations.length) > 0 && (
        <Block title="Key facts">
          <dl className="grid gap-4 sm:grid-cols-2">
            {facts.parties.length > 0 && <div><dt className="label mb-2">Parties</dt><dd className="space-y-1 text-sm">{facts.parties.map((p, i) => <div key={i}><span className="font-medium">{p.role}:</span> {p.name}</div>)}</dd></div>}
            {[['Dates', facts.dates], ['Amounts', facts.amounts], ['Durations', facts.durations]].map(([l, arr]) => arr.length > 0 && (
              <div key={l}><dt className="label mb-2">{l}</dt><dd className="flex flex-wrap gap-1.5">{arr.map((x) => <Pill key={x}>{x}</Pill>)}</dd></div>
            ))}
          </dl>
        </Block>
      )}

      <Block title="Missing clauses" count={r.clauses_missing.length}>
        {r.clauses_missing.length === 0 ? (
          <p className="flex items-center gap-2 text-sm text-good"><CheckCircle2 className="h-4 w-4" /> All expected clauses were found.</p>
        ) : (
          <ul className="space-y-3">
            {r.clauses_missing.map((m) => (
              <li key={m.key} className="rounded-xl border border-ink/10 p-4">
                <div className="flex flex-wrap items-center gap-2">
                  <XCircle className="h-4 w-4 text-bad" /><span className="font-semibold">{m.label}</span><Pill tone={m.importance}>{m.importance} priority</Pill>
                </div>
                <p className="mt-1 text-sm text-ink-500">{m.why}</p>
                <p className="mt-1 text-sm"><span className="font-medium">Suggestion: </span>{m.suggestion}</p>
              </li>
            ))}
          </ul>
        )}
      </Block>

      {r.risks.length > 0 && (
        <Block title="Risky wording" count={r.risks.length}>
          <ul className="space-y-3">
            {r.risks.map((k) => (
              <li key={k.label} className="rounded-xl border border-ink/10 p-4">
                <div className="flex flex-wrap items-center gap-2"><AlertTriangle className="h-4 w-4 text-warn" /><span className="font-semibold">{k.label}</span><Pill tone={k.severity}>{k.severity}</Pill></div>
                <p className="mt-1 text-sm text-ink-500">{k.explanation}</p>
                {k.excerpt && <p className="mt-2 rounded-md bg-paper px-3 py-2 text-xs italic text-ink-700">{k.excerpt}</p>}
              </li>
            ))}
          </ul>
        </Block>
      )}

      <Block title="Clauses found" count={r.clauses_found.length}>
        <div className="flex flex-wrap gap-2">
          {r.clauses_found.map((c) => <span key={c.key} className="inline-flex items-center gap-1.5 rounded-full bg-good/10 px-3 py-1 text-xs font-medium text-good"><CheckCircle2 className="h-3.5 w-3.5" />{c.label}</span>)}
        </div>
      </Block>

      {r.clauses.length > 0 && (
        <Block title="Clause breakdown" count={r.clauses.length}>
          <button className="mb-3 flex items-center gap-1 text-sm font-medium text-brass-dark" onClick={() => setShowClauses(!showClauses)} aria-expanded={showClauses}>
            {showClauses ? 'Hide' : 'Show'} each clause <ChevronDown className={`h-4 w-4 transition ${showClauses ? 'rotate-180' : ''}`} />
          </button>
          {showClauses && (
            <ol className="space-y-2">
              {r.clauses.map((c, i) => (
                <li key={i} className="flex gap-3 rounded-lg bg-paper px-3 py-2 text-sm">
                  <span className="w-6 shrink-0 font-serif font-semibold text-brass-dark">{c.no || '•'}</span>
                  <span className="flex-1">{c.text}</span>
                  <Pill>{c.topic}</Pill>
                </li>
              ))}
            </ol>
          )}
        </Block>
      )}

      {[['Laws cited in the document', r.laws_mentioned], ['Related laws worth reading', r.laws_suggested]].map(([t, arr]) => arr.length > 0 && (
        <Block key={t} title={t} count={arr.length}>
          <div className="grid gap-2 sm:grid-cols-2">
            {arr.map((l) => (
              <button key={l.id} onClick={() => onOpenLaw(l.id)} className="flex items-center gap-2 rounded-xl border border-ink/10 px-3 py-2 text-left text-sm hover:border-brass/60">
                <ActBadge act={l.act} /><span className="font-semibold">{l.section}</span><span className="line-clamp-1 text-ink-500">{l.title}</span>
              </button>
            ))}
          </div>
        </Block>
      ))}
      <Disclaimer>{r.disclaimer}</Disclaimer>
    </div>
  )
}

export default function Documents() {
  const [text, setText] = useState('')
  const [file, setFile] = useState(null)
  const [docType, setDocType] = useState('')
  const [samples, setSamples] = useState([])
  const [result, setResult] = useState(null)
  const [error, setError] = useState('')
  const [busy, setBusy] = useState(false)
  const [openLaw, setOpenLaw] = useState(null)
  const [drag, setDrag] = useState(false)
  const input = useRef(null)
  const out = useRef(null)

  useEffect(() => { api.samples().then((r) => setSamples(r.items)).catch(() => {}) }, [])

  function pick(f) {
    if (!f) return
    if (!/\.(pdf|docx|txt)$/i.test(f.name)) return setError('Please choose a .pdf, .docx or .txt file.')
    if (f.size > 5 * 1024 * 1024) return setError('File is larger than 5 MB.')
    setError(''); setFile(f); setText('')
  }

  async function run() {
    setError(''); setResult(null)
    if (!file && text.trim().split(/\s+/).length < 15) return setError('Paste at least a few sentences, or upload a file.')
    setBusy(true)
    try {
      const r = await api.analyze({ file, text, docType })
      setResult(r)
      setTimeout(() => out.current?.scrollIntoView({ behavior: 'smooth', block: 'start' }), 50)
    } catch (e) {
      setError(e.message)
    } finally {
      setBusy(false)
    }
  }

  return (
    <div className="mx-auto max-w-4xl px-4 py-10 sm:px-6">
      <PageHeader eyebrow="Document Review" title="Check a document for gaps and risks">
        Upload or paste an agreement, contract, notice or FIR. Lexora detects the type, checks it against a clause checklist and flags risky wording.
      </PageHeader>

      <div className="card p-5 sm:p-6">
        <div
          onDragOver={(e) => { e.preventDefault(); setDrag(true) }} onDragLeave={() => setDrag(false)}
          onDrop={(e) => { e.preventDefault(); setDrag(false); pick(e.dataTransfer.files[0]) }}
          className={`flex flex-col items-center rounded-xl border-2 border-dashed px-4 py-7 text-center transition ${drag ? 'border-brass bg-brass-light/40' : 'border-ink/20'}`}
        >
          {file ? (
            <p className="flex items-center gap-2 text-sm font-medium"><FileText className="h-5 w-5 text-brass-dark" />{file.name}
              <button className="text-xs font-normal text-bad underline" onClick={() => { setFile(null); if (input.current) input.current.value = '' }}>remove</button></p>
          ) : (
            <>
              <Upload className="mb-2 h-6 w-6 text-ink-500" />
              <p className="text-sm">Drag a file here, or <button className="font-medium text-brass-dark underline" onClick={() => input.current?.click()}>browse</button></p>
              <p className="mt-1 text-xs text-ink-500">PDF, DOCX or TXT, up to 5 MB</p>
            </>
          )}
          <input ref={input} type="file" accept=".pdf,.docx,.txt" className="sr-only" aria-label="Upload document" onChange={(e) => pick(e.target.files[0])} />
        </div>

        {!file && (
          <>
            <p className="my-4 text-center text-xs uppercase tracking-wider text-ink-500">or paste text</p>
            <label htmlFor="doc" className="sr-only">Document text</label>
            <textarea id="doc" className="input min-h-[180px] font-mono text-xs leading-relaxed" placeholder="Paste the document text here..." value={text} onChange={(e) => setText(e.target.value)} />
            {samples.length > 0 && (
              <div className="mt-3 flex flex-wrap items-center gap-2">
                <span className="text-xs text-ink-500">Try a sample:</span>
                {samples.map((s) => <button key={s.key} className="rounded-full border border-ink/15 px-3 py-1 text-xs font-medium hover:border-brass" onClick={() => setText(s.text)}>{s.label}</button>)}
              </div>
            )}
          </>
        )}

        <div className="mt-5 flex flex-col gap-3 sm:flex-row sm:items-center sm:justify-between">
          <label className="flex items-center gap-2 text-sm">Document type
            <select className="input w-auto" value={docType} onChange={(e) => setDocType(e.target.value)}>
              {TYPES.map(([v, l]) => <option key={v} value={v}>{l}</option>)}
            </select>
          </label>
          <button className="btn-primary" onClick={run} disabled={busy}>{busy ? 'Analysing...' : 'Analyse document'}</button>
        </div>
        <div className="mt-4"><ErrorBox message={error} />{busy && <Spinner label="Reading your document..." />}</div>
      </div>

      <div ref={out} className="mt-8 scroll-mt-24">
        {result && <Results r={result} onOpenLaw={setOpenLaw} />}
      </div>
      {openLaw && <SectionModal id={openLaw} onClose={() => setOpenLaw(null)} onOpen={setOpenLaw} />}
    </div>
  )
}
