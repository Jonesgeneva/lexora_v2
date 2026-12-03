import { useEffect, useState } from 'react'
import { X } from 'lucide-react'
import { api } from '../api.js'
import { ActBadge, ErrorBox, Spinner } from './UI.jsx'

// The "Go-Through Sheet": one law section laid out in six fixed rows.
export default function SectionModal({ id, onClose, onOpen }) {
  const [law, setLaw] = useState(null)
  const [error, setError] = useState('')

  useEffect(() => {
    setLaw(null); setError('')
    api.law(id).then(setLaw).catch((e) => setError(e.message))
  }, [id])

  useEffect(() => {
    const onKey = (e) => e.key === 'Escape' && onClose()
    window.addEventListener('keydown', onKey)
    document.body.style.overflow = 'hidden'
    return () => { window.removeEventListener('keydown', onKey); document.body.style.overflow = '' }
  }, [onClose])

  const Row = ({ label, children }) => (
    <div className="grid gap-1 border-t border-ink/10 py-4 sm:grid-cols-[150px_1fr] sm:gap-4">
      <dt className="label pt-0.5">{label}</dt>
      <dd className="text-sm leading-relaxed">{children}</dd>
    </div>
  )

  return (
    <div className="fixed inset-0 z-40 flex items-end justify-center bg-ink/50 p-0 sm:items-center sm:p-6" onClick={onClose} role="dialog" aria-modal="true" aria-label="Law section details">
      <div className="rise max-h-[92vh] w-full max-w-2xl overflow-y-auto rounded-t-2xl bg-white p-6 shadow-2xl sm:rounded-2xl" onClick={(e) => e.stopPropagation()}>
        <div className="mb-4 flex items-start justify-between gap-4">
          <div>
            {law && (
              <div className="mb-2 flex flex-wrap items-center gap-2">
                <ActBadge act={law.act} />
                <span className="text-xs text-ink-500">{law.act_name}</span>
              </div>
            )}
            <h2 className="text-2xl font-semibold">{law ? `Section ${law.section}` : 'Loading...'}</h2>
            {law && <p className="mt-1 text-ink-700">{law.title}</p>}
          </div>
          <button onClick={onClose} className="rounded-md p-1.5 hover:bg-ink/5" aria-label="Close"><X className="h-5 w-5" /></button>
        </div>
        <ErrorBox message={error} />
        {!law && !error && <Spinner label="Loading section..." />}
        {law && (
          <dl>
            <Row label="Easy meaning">{law.meaning}</Row>
            <Row label="Punishment"><span className="font-medium">{law.punishment}</span></Row>
            <Row label="Example">{law.example}</Row>
            {law.new_code && <Row label="Newer code">{law.new_code} (Bharatiya law that replaced it from 1 July 2024)</Row>}
            <Row label="Related sections">
              <div className="flex flex-wrap gap-2">
                {law.related_items.map((r) => (
                  <button key={r.id} onClick={() => onOpen(r.id)} className="rounded-lg border border-ink/15 px-2.5 py-1 text-xs font-medium hover:border-brass hover:bg-brass-light/40">
                    {r.act} {r.section}
                  </button>
                ))}
                {!law.related_items.length && <span className="text-ink-500">None listed</span>}
              </div>
            </Row>
          </dl>
        )}
      </div>
    </div>
  )
}
