import { useEffect, useState } from 'react'
import { useSearchParams } from 'react-router-dom'
import { Search } from 'lucide-react'
import { api } from '../api.js'
import { ErrorBox, PageHeader, Spinner } from '../components/UI.jsx'
import SectionCard from '../components/SectionCard.jsx'
import SectionModal from '../components/SectionModal.jsx'

function Glossary() {
  const [q, setQ] = useState('')
  const [items, setItems] = useState([])
  useEffect(() => { const t = setTimeout(() => api.glossary(q).then((r) => setItems(r.items)).catch(() => {}), 200); return () => clearTimeout(t) }, [q])
  return (
    <div>
      <div className="relative mb-6 max-w-md">
        <Search className="absolute left-3 top-3 h-4 w-4 text-ink-500" />
        <input className="input pl-9" placeholder="Search legal terms..." value={q} onChange={(e) => setQ(e.target.value)} aria-label="Search glossary" />
      </div>
      <dl className="grid gap-4 md:grid-cols-2">
        {items.map((g) => (
          <div key={g.term} className="card p-5">
            <dt className="font-serif text-lg font-semibold">{g.term}</dt>
            <dd className="mt-1 text-sm text-ink-500">{g.meaning}</dd>
          </div>
        ))}
      </dl>
      {!items.length && <p className="text-sm text-ink-500">No terms match.</p>}
    </div>
  )
}

export default function Laws() {
  const [params, setParams] = useSearchParams()
  const [tab, setTab] = useState('sections')
  const [q, setQ] = useState('')
  const [act, setAct] = useState('')
  const [category, setCategory] = useState('')
  const [data, setData] = useState(null)
  const [error, setError] = useState('')
  const [loading, setLoading] = useState(true)
  const openId = params.get('id')

  useEffect(() => {
    setLoading(true)
    const t = setTimeout(() => {
      api.laws({ q, act, category })
        .then((r) => { setData(r); setError('') })
        .catch((e) => setError(e.message))
        .finally(() => setLoading(false))
    }, 250)
    return () => clearTimeout(t)
  }, [q, act, category])

  const open = (id) => setParams({ id })
  const close = () => setParams({})

  return (
    <div className="mx-auto max-w-6xl px-4 py-10 sm:px-6">
      <PageHeader eyebrow="Law Go-Through Sheet" title="Browse Indian law sections">
        Each section has an easy meaning, punishment, example and related sections. Where available, the newer BNS, BNSS or BSA number is shown.
      </PageHeader>

      <div className="mb-6 inline-flex rounded-lg border border-ink/15 bg-white p-1" role="tablist">
        {[['sections', 'Sections'], ['glossary', 'Glossary']].map(([k, l]) => (
          <button key={k} role="tab" aria-selected={tab === k} onClick={() => setTab(k)} className={`rounded-md px-4 py-1.5 text-sm font-medium ${tab === k ? 'bg-ink text-white' : 'text-ink-700'}`}>{l}</button>
        ))}
      </div>

      {tab === 'glossary' ? <Glossary /> : (
        <>
          <div className="mb-4 flex flex-col gap-3 md:flex-row">
            <div className="relative flex-1">
              <Search className="absolute left-3 top-3 h-4 w-4 text-ink-500" />
              <input className="input pl-9" placeholder='Search by topic or section, e.g. "bail", "cheating", "section 498A"' value={q} onChange={(e) => setQ(e.target.value)} aria-label="Search sections" />
            </div>
            <select className="input md:w-56" value={category} onChange={(e) => setCategory(e.target.value)} aria-label="Category">
              <option value="">All categories</option>
              {data?.categories.map((c) => <option key={c}>{c}</option>)}
            </select>
          </div>
          <div className="mb-6 flex flex-wrap gap-2" aria-label="Filter by Act">
            <button onClick={() => setAct('')} className={`rounded-full border px-3 py-1 text-xs font-medium ${!act ? 'border-ink bg-ink text-white' : 'border-ink/15 bg-white'}`}>All Acts</button>
            {data && Object.entries(data.acts).map(([code, name]) => (
              <button key={code} title={name} onClick={() => setAct(act === code ? '' : code)} className={`rounded-full border px-3 py-1 text-xs font-medium ${act === code ? 'border-ink bg-ink text-white' : 'border-ink/15 bg-white hover:border-ink/40'}`}>{code}</button>
            ))}
          </div>
          <ErrorBox message={error} />
          {loading && !data && <Spinner label="Loading sections..." />}
          {data && (
            <>
              <p className="mb-3 text-sm text-ink-500" aria-live="polite">{data.count} {data.count === 1 ? 'section' : 'sections'}{act && ` in ${data.acts[act]}`}</p>
              <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-3">
                {data.items.map((l) => <SectionCard key={l.id} law={l} onOpen={open} />)}
              </div>
              {!data.count && <p className="py-12 text-center text-ink-500">No sections match. Try a simpler word like "bail" or "theft".</p>}
            </>
          )}
        </>
      )}
      {openId && <SectionModal id={openId} onClose={close} onOpen={open} />}
    </div>
  )
}
