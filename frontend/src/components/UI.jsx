import { AlertTriangle, Loader2 } from 'lucide-react'

export function Logo({ light = false }) {
  return (
    <span className="flex items-center gap-2.5">
      <svg width="30" height="30" viewBox="0 0 32 32" aria-hidden="true">
        <rect width="32" height="32" rx="8" fill={light ? '#F8F5EE' : '#0E1B2C'} />
        <path d="M16 6v18M9 24h14M8 11h16M8 11l-3 7a3.5 3.5 0 0 0 6 0zM24 11l-3 7a3.5 3.5 0 0 0 6 0z"
          stroke={light ? '#0E1B2C' : '#E9C77A'} strokeWidth="1.8" fill="none" strokeLinecap="round" strokeLinejoin="round" />
      </svg>
      <span className={`font-serif text-xl font-semibold ${light ? 'text-white' : 'text-ink'}`}>Lexora</span>
    </span>
  )
}

export function PageHeader({ eyebrow, title, children }) {
  return (
    <div className="mb-8 max-w-2xl">
      {eyebrow && <p className="label mb-2 text-brass-dark">{eyebrow}</p>}
      <h1 className="text-3xl font-semibold sm:text-4xl">{title}</h1>
      {children && <p className="mt-3 text-ink-500">{children}</p>}
    </div>
  )
}

export function Spinner({ label = 'Working...' }) {
  return (
    <div className="flex items-center gap-2 text-sm text-ink-500" role="status">
      <Loader2 className="h-4 w-4 animate-spin" /> {label}
    </div>
  )
}

export function ErrorBox({ message }) {
  if (!message) return null
  return (
    <div className="flex items-start gap-2 rounded-lg border border-bad/30 bg-bad/5 p-3 text-sm text-bad" role="alert">
      <AlertTriangle className="mt-0.5 h-4 w-4 shrink-0" /> <span>{message}</span>
    </div>
  )
}

export function Disclaimer({ children }) {
  return (
    <p className="mt-6 rounded-lg border border-brass/30 bg-brass-light/40 px-4 py-3 text-xs leading-relaxed text-ink-700">
      {children || 'Lexora gives general legal information for learning. It is not legal advice and does not create a lawyer-client relationship. Please verify with the official text of the law or consult a licensed advocate.'}
    </p>
  )
}

const ACT_STYLES = {
  IPC: 'bg-red-50 text-red-800', CrPC: 'bg-orange-50 text-orange-800', CPC: 'bg-sky-50 text-sky-800',
  EA: 'bg-violet-50 text-violet-800', IT: 'bg-cyan-50 text-cyan-800', CPA: 'bg-emerald-50 text-emerald-800',
  NI: 'bg-amber-50 text-amber-800', CONST: 'bg-indigo-50 text-indigo-800', RTI: 'bg-teal-50 text-teal-800',
  DV: 'bg-pink-50 text-pink-800', DP: 'bg-rose-50 text-rose-800', GRA: 'bg-lime-50 text-lime-800',
  TPA: 'bg-stone-100 text-stone-800', RA: 'bg-stone-100 text-stone-800', ICA: 'bg-blue-50 text-blue-800',
}
export function ActBadge({ act }) {
  return <span className={`rounded-md px-2 py-0.5 text-xs font-semibold ${ACT_STYLES[act] || 'bg-ink/5 text-ink'}`}>{act}</span>
}

export function Pill({ children, tone = 'neutral' }) {
  const tones = {
    neutral: 'bg-ink/5 text-ink-700', good: 'bg-good/10 text-good', bad: 'bg-bad/10 text-bad',
    warn: 'bg-warn/15 text-warn', high: 'bg-bad/10 text-bad', medium: 'bg-warn/15 text-warn', low: 'bg-ink/5 text-ink-500',
  }
  return <span className={`inline-flex items-center rounded-full px-2.5 py-0.5 text-xs font-medium ${tones[tone]}`}>{children}</span>
}
