import { useEffect, useState } from 'react'
import { Link } from 'react-router-dom'
import { ArrowRight, BookOpen, FileSearch, Gavel, MessageSquareText } from 'lucide-react'
import { api } from '../api.js'
import { Disclaimer } from '../components/UI.jsx'

const features = [
  { to: '/ask', icon: MessageSquareText, title: 'Ask Lexora', text: 'Ask in plain English or by section number. Answers come from the law database, with sources.' },
  { to: '/laws', icon: BookOpen, title: 'Law Go-Through Sheet', text: 'Browse sections with easy meaning, punishment, an example and related sections.' },
  { to: '/documents', icon: FileSearch, title: 'Document Review', text: 'Upload a rental agreement, contract or notice. Find missing clauses and risky wording.' },
  { to: '/insight', icon: Gavel, title: 'Case Insight', text: 'Describe your facts and see which points help or hurt, with evidence to gather next.' },
]

export default function Home() {
  const [stats, setStats] = useState(null)
  useEffect(() => { api.stats().then(setStats).catch(() => {}) }, [])
  const figures = [
    [stats?.sections ?? '84', 'law sections'],
    [stats?.acts ?? '15', 'Acts covered'],
    [stats?.glossary_terms ?? '32', 'legal terms'],
    ['4', 'tools in one place'],
  ]
  return (
    <>
      <section className="bg-ink text-white">
        <div className="mx-auto grid max-w-6xl items-center gap-10 px-4 py-16 sm:px-6 md:grid-cols-[1.1fr_.9fr] md:py-24">
          <div className="rise">
            <p className="label mb-4 text-brass-light/80">Indian law, made readable</p>
            <h1 className="text-4xl font-semibold leading-[1.1] sm:text-5xl">Understand the law before you need a lawyer.</h1>
            <p className="mt-5 max-w-lg text-lg text-ink-300">
              Lexora explains Indian laws in simple language, reviews your documents for gaps, and shows how strong your facts look on paper.
            </p>
            <div className="mt-8 flex flex-wrap gap-3">
              <Link to="/ask" className="btn-brass">Ask a question <ArrowRight className="h-4 w-4" /></Link>
              <Link to="/laws" className="btn border border-white/25 text-white hover:bg-white/10">Browse the law sheet</Link>
            </div>
          </div>
          <div className="rise hidden md:block" style={{ animationDelay: '.1s' }} aria-hidden="true">
            <div className="rounded-2xl border border-white/10 bg-ink-800 p-5 shadow-2xl">
              <div className="mb-3 ml-auto w-fit max-w-[85%] rounded-xl bg-brass px-4 py-2.5 text-sm">My cheque bounced. What should I do?</div>
              <div className="rounded-xl bg-white/[.06] p-4 text-sm leading-relaxed text-ink-300">
                <span className="font-semibold text-white">NI 138.</span> Send a written demand notice within 30 days of the bank's return memo. The drawer then has 15 days to pay. If unpaid, file a complaint within 1 month.
                <div className="mt-3 flex gap-2">
                  <span className="rounded-md bg-white/10 px-2 py-0.5 text-xs text-white">NI 138</span>
                  <span className="rounded-md bg-white/10 px-2 py-0.5 text-xs text-white">ICA 73</span>
                </div>
              </div>
            </div>
          </div>
        </div>
      </section>

      <section className="mx-auto max-w-6xl px-4 sm:px-6">
        <dl className="-mt-8 grid grid-cols-2 divide-x divide-ink/10 rounded-2xl border border-ink/10 bg-white shadow-card md:grid-cols-4">
          {figures.map(([n, l]) => (
            <div key={l} className="px-5 py-5 text-center">
              <dt className="sr-only">{l}</dt>
              <dd className="font-serif text-3xl font-semibold">{n}</dd>
              <p className="text-xs text-ink-500">{l}</p>
            </div>
          ))}
        </dl>
      </section>

      <section className="mx-auto mt-16 max-w-6xl px-4 sm:px-6">
        <h2 className="text-2xl font-semibold sm:text-3xl">What you can do here</h2>
        <div className="mt-6 grid gap-5 sm:grid-cols-2">
          {features.map(({ to, icon: Icon, title, text }) => (
            <Link key={to} to={to} className="card group flex gap-4 p-6 transition hover:-translate-y-0.5 hover:border-brass/60">
              <span className="flex h-11 w-11 shrink-0 items-center justify-center rounded-xl bg-brass-light text-brass-dark"><Icon className="h-5 w-5" /></span>
              <span>
                <span className="flex items-center gap-1 font-serif text-lg font-semibold">{title}<ArrowRight className="h-4 w-4 opacity-0 transition group-hover:opacity-100" /></span>
                <span className="mt-1 block text-sm text-ink-500">{text}</span>
              </span>
            </Link>
          ))}
        </div>
      </section>

      <section className="mx-auto mt-16 max-w-6xl px-4 sm:px-6">
        <h2 className="text-2xl font-semibold sm:text-3xl">How answers are produced</h2>
        <ol className="mt-6 grid gap-5 md:grid-cols-3">
          {[
            ['Search the law database', 'Your question is matched to sections using TF-IDF search and exact section lookup (including BNS numbers).'],
            ['Build the answer from the text', 'The answer is composed from the stored meaning, punishment and example. Nothing is invented.'],
            ['Show the sources', 'Every answer lists the sections it came from, so you can read the original and verify.'],
          ].map(([t, d], i) => (
            <li key={t} className="card p-6">
              <span className="font-serif text-3xl font-semibold text-brass">0{i + 1}</span>
              <h3 className="mt-2 text-lg font-semibold">{t}</h3>
              <p className="mt-1 text-sm text-ink-500">{d}</p>
            </li>
          ))}
        </ol>
        <Disclaimer />
      </section>
    </>
  )
}
