import { useRef, useState } from 'react'
import { ArrowRight, CircleCheck, CircleMinus, Lightbulb } from 'lucide-react'
import { api } from '../api.js'
import { ActBadge, Disclaimer, ErrorBox, PageHeader, Pill, Spinner } from '../components/UI.jsx'
import SectionModal from '../components/SectionModal.jsx'

const EXAMPLES = [
  ['Wrongful termination', 'My employer terminated me without any notice or reason. I have my appointment letter, payslips and emails from HR. My last two months salary is unpaid.'],
  ['Cheque bounce', 'A friend gave me a cheque of 2 lakh to repay a loan. It bounced for insufficient funds. I sent a legal notice within 30 days and he has not paid even after 15 days. I have a written loan agreement.'],
  ['Defective product', 'I bought a laptop last month and it stopped working. I have the invoice and it is under warranty. I emailed customer care but the seller refused a refund.'],
  ['Theft case', 'My phone was stolen. There is CCTV footage and an eyewitness saw the accused. The FIR was filed the same day and the phone was recovered from him.'],
]

function Gauge({ value }) {
  const color = value >= 70 ? '#2F7D5B' : value >= 55 ? '#B5832E' : value >= 40 ? '#C4881C' : '#B54A3C'
  return (
    <div className="relative mx-auto w-56" role="img" aria-label={`Strength ${value} out of 100`}>
      <svg viewBox="0 0 100 58" className="w-full">
        <path d="M10 50 A40 40 0 0 1 90 50" fill="none" stroke="#0E1B2C14" strokeWidth="9" strokeLinecap="round" pathLength="100" />
        <path d="M10 50 A40 40 0 0 1 90 50" fill="none" stroke={color} strokeWidth="9" strokeLinecap="round" pathLength="100" strokeDasharray={`${value} 100`} style={{ transition: 'stroke-dasharray .8s ease' }} />
      </svg>
      <div className="absolute inset-x-0 bottom-0 text-center">
        <span className="font-serif text-4xl font-semibold">{value}</span><span className="text-sm text-ink-500">/100</span>
      </div>
    </div>
  )
}

function Factor({ f, good }) {
  return (
    <li className="flex gap-3 rounded-xl border border-ink/10 p-3">
      {good ? <CircleCheck className="mt-0.5 h-5 w-5 shrink-0 text-good" /> : <CircleMinus className="mt-0.5 h-5 w-5 shrink-0 text-bad" />}
      <div className="min-w-0 flex-1">
        <div className="flex items-start justify-between gap-2">
          <p className="text-sm font-semibold">{f.label}</p>
          <span className={`shrink-0 text-xs font-semibold ${good ? 'text-good' : 'text-bad'}`}>{f.weight > 0 ? '+' : ''}{f.weight}</span>
        </div>
        <p className="text-xs text-ink-500">{f.why}</p>
      </div>
    </li>
  )
}

export default function Predictor() {
  const [facts, setFacts] = useState('')
  const [role, setRole] = useState('claimant')
  const [result, setResult] = useState(null)
  const [error, setError] = useState('')
  const [busy, setBusy] = useState(false)
  const [openLaw, setOpenLaw] = useState(null)
  const out = useRef(null)

  async function run() {
    setError('')
    if (facts.trim().split(/\s+/).length < 8) return setError('Please describe the case in a few sentences (at least 8 words).')
    setBusy(true); setResult(null)
    try {
      setResult(await api.predict(facts, role))
      setTimeout(() => out.current?.scrollIntoView({ behavior: 'smooth', block: 'start' }), 50)
    } catch (e) { setError(e.message) } finally { setBusy(false) }
  }

  return (
    <div className="mx-auto max-w-4xl px-4 py-10 sm:px-6">
      <PageHeader eyebrow="Case Insight" title="How strong do your facts look?">
        Describe what happened. Lexora spots the facts that help or hurt your position, and shows what evidence to collect next. It explains every point, so you can see why.
      </PageHeader>

      <div className="card p-5 sm:p-6">
        <fieldset>
          <legend className="label mb-2">I am the</legend>
          <div className="inline-flex rounded-lg border border-ink/15 p-1">
            {[['claimant', 'Complainant / claimant'], ['defendant', 'Accused / respondent']].map(([v, l]) => (
              <label key={v} className={`cursor-pointer rounded-md px-3 py-1.5 text-sm font-medium ${role === v ? 'bg-ink text-white' : 'text-ink-700'}`}>
                <input type="radio" name="role" value={v} checked={role === v} onChange={() => setRole(v)} className="sr-only" />{l}
              </label>
            ))}
          </div>
        </fieldset>
        <label htmlFor="facts" className="label mb-2 mt-5 block">Facts of the case</label>
        <textarea id="facts" className="input min-h-[170px] leading-relaxed" maxLength={6000} placeholder="Who did what, when? Mention documents, witnesses, messages, notices sent and any delays." value={facts} onChange={(e) => setFacts(e.target.value)} />
        <div className="mt-3 flex flex-wrap items-center gap-2">
          <span className="text-xs text-ink-500">Examples:</span>
          {EXAMPLES.map(([l, t]) => <button key={l} className="rounded-full border border-ink/15 px-3 py-1 text-xs font-medium hover:border-brass" onClick={() => { setFacts(t); setRole('claimant') }}>{l}</button>)}
        </div>
        <div className="mt-5 flex items-center justify-between gap-3">
          <p className="text-xs text-ink-500">{facts.length}/6000</p>
          <button className="btn-primary" onClick={run} disabled={busy}>{busy ? 'Assessing...' : 'Assess my case'}<ArrowRight className="h-4 w-4" /></button>
        </div>
        <div className="mt-4"><ErrorBox message={error} />{busy && <Spinner label="Weighing the facts..." />}</div>
      </div>

      <div ref={out} className="mt-8 scroll-mt-24">
        {result && (
          <div className="space-y-5" aria-live="polite">
            <div className="card rise p-6 text-center">
              <p className="label">{result.case_type_label}</p>
              <div className="mt-3"><Gauge value={result.strength} /></div>
              <h2 className="mt-2 text-2xl font-semibold">{result.band}</h2>
              <p className="mt-1 text-sm text-ink-500">Position of the {result.role === 'claimant' ? 'complainant / claimant' : 'accused / respondent'}. Confidence in this reading: <Pill tone={result.confidence === 'High' ? 'good' : result.confidence === 'Medium' ? 'warn' : 'neutral'}>{result.confidence}</Pill></p>
              {result.confidence === 'Low' && <p className="mx-auto mt-3 max-w-md text-xs text-ink-500">Few clear facts were found. Add details about documents, witnesses, dates and notices for a more useful reading.</p>}
            </div>

            <div className="grid gap-5 md:grid-cols-2">
              <section className="card rise p-5">
                <h3 className="mb-3 text-lg font-semibold">What helps</h3>
                <ul className="space-y-2">{result.factors_for.map((f) => <Factor key={f.key} f={f} good />)}</ul>
                {!result.factors_for.length && <p className="text-sm text-ink-500">No clearly helpful facts found yet.</p>}
              </section>
              <section className="card rise p-5">
                <h3 className="mb-3 text-lg font-semibold">What hurts</h3>
                <ul className="space-y-2">{result.factors_against.map((f) => <Factor key={f.key} f={f} />)}</ul>
                {!result.factors_against.length && <p className="text-sm text-ink-500">No clear weaknesses found.</p>}
              </section>
            </div>

            {result.missing_evidence.length > 0 && (
              <section className="card rise p-5">
                <h3 className="mb-3 flex items-center gap-2 text-lg font-semibold"><Lightbulb className="h-5 w-5 text-brass" />Evidence that would strengthen the case</h3>
                <ul className="space-y-2 text-sm">{result.missing_evidence.map((m) => <li key={m.label}><span className="font-medium">{m.label}.</span> <span className="text-ink-500">{m.why}</span></li>)}</ul>
              </section>
            )}

            <section className="card rise p-5">
              <h3 className="mb-3 text-lg font-semibold">Suggested next steps</h3>
              <ol className="list-decimal space-y-1.5 pl-5 text-sm">{result.next_steps.map((s) => <li key={s}>{s}</li>)}</ol>
            </section>

            <section className="card rise p-5">
              <h3 className="mb-3 text-lg font-semibold">Relevant laws</h3>
              <div className="grid gap-2 sm:grid-cols-2">
                {result.relevant_laws.map((l) => (
                  <button key={l.id} onClick={() => setOpenLaw(l.id)} className="flex items-center gap-2 rounded-xl border border-ink/10 px-3 py-2 text-left text-sm hover:border-brass/60">
                    <ActBadge act={l.act} /><span className="font-semibold">{l.section}</span><span className="line-clamp-1 text-ink-500">{l.title}</span>
                  </button>
                ))}
              </div>
            </section>

            <p className="rounded-lg bg-ink/5 px-4 py-3 text-xs text-ink-700"><span className="font-semibold">How this works: </span>{result.method}</p>
            <Disclaimer>{result.disclaimer}</Disclaimer>
          </div>
        )}
      </div>
      {openLaw && <SectionModal id={openLaw} onClose={() => setOpenLaw(null)} onOpen={setOpenLaw} />}
    </div>
  )
}
