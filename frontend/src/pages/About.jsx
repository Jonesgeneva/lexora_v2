import { ArrowRight, ArrowDown } from 'lucide-react'
import { Disclaimer, PageHeader } from '../components/UI.jsx'

const Box = ({ title, children, tone = 'bg-white' }) => (
  <div className={`card ${tone} p-4`}><p className="font-semibold">{title}</p><p className="mt-1 text-xs text-ink-500">{children}</p></div>
)

export default function About() {
  return (
    <div className="mx-auto max-w-4xl px-4 py-10 sm:px-6">
      <PageHeader eyebrow="How it works" title="Architecture and design choices">
        Lexora is a three-layer web application: a React interface, a FastAPI service and a JSON law database. Nothing is hidden, and every result can be traced back to a rule or a stored section.
      </PageHeader>

      <section className="card p-6">
        <h2 className="mb-5 text-xl font-semibold">System architecture</h2>
        <div className="grid items-center gap-3 md:grid-cols-[1fr_auto_1fr_auto_1fr]">
          <Box title="React + Tailwind" tone="bg-brass-light/40">Pages: Home, Ask, Law Sheet, Documents, Case Insight. Runs in the browser.</Box>
          <ArrowRight className="mx-auto hidden text-ink-300 md:block" /><ArrowDown className="mx-auto text-ink-300 md:hidden" />
          <Box title="FastAPI (REST /api)">Validates input with Pydantic, runs the services and returns JSON.</Box>
          <ArrowRight className="mx-auto hidden text-ink-300 md:block" /><ArrowDown className="mx-auto text-ink-300 md:hidden" />
          <Box title="laws.json + glossary.json" tone="bg-ink/5">84 sections across 15 Acts, easy meanings, punishments, examples and cross references.</Box>
        </div>
        <div className="mt-5 grid gap-3 sm:grid-cols-2 lg:grid-cols-4">
          <Box title="Knowledge service">TF-IDF vectors plus exact section lookup (IPC/BNS numbers).</Box>
          <Box title="Assistant service">Composes answers from retrieved sections. Optional LLM only rewrites them.</Box>
          <Box title="Document service">Text extraction, type detection, clause checklist, risk rules, summary.</Box>
          <Box title="Case Insight service">Weighted factor scoring with a reason for each factor.</Box>
        </div>
      </section>

      <section className="mt-6 grid gap-5 md:grid-cols-2">
        <div className="card p-6">
          <h2 className="mb-3 text-xl font-semibold">Design choices</h2>
          <ul className="space-y-2.5 text-sm text-ink-700">
            <li><strong>Retrieval first.</strong> Answers come from stored law text, so the system cannot make up sections.</li>
            <li><strong>Runs offline.</strong> TF-IDF search needs no GPU or paid API. An LLM (Ollama or OpenAI) is optional.</li>
            <li><strong>Explainable.</strong> Missing clauses and case factors each show the rule behind them.</li>
            <li><strong>BNS aware.</strong> Old IPC, CrPC and Evidence Act sections show their newer BNS, BNSS and BSA numbers.</li>
          </ul>
        </div>
        <div className="card p-6">
          <h2 className="mb-3 text-xl font-semibold">Honest limits</h2>
          <ul className="space-y-2.5 text-sm text-ink-700">
            <li>The database covers 84 commonly used sections, not the whole statute book.</li>
            <li>Case Insight is a transparent scoring guide. It is not a trained model and does not predict court judgments.</li>
            <li>Scanned PDFs need OCR. Paste the text if upload fails.</li>
            <li>Laws change. Always verify against the official text.</li>
          </ul>
        </div>
      </section>

      <section className="card mt-6 p-6">
        <h2 className="mb-3 text-xl font-semibold">Technology</h2>
        <div className="flex flex-wrap gap-2 text-xs">
          {['React 18', 'Vite', 'Tailwind CSS', 'React Router', 'FastAPI', 'Pydantic', 'scikit-learn (TF-IDF)', 'pypdf', 'python-docx', 'pytest'].map((t) => <span key={t} className="rounded-full bg-ink/5 px-3 py-1 font-medium">{t}</span>)}
        </div>
      </section>
      <Disclaimer />
    </div>
  )
}
