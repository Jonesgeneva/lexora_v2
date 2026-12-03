import { ArrowUpRight } from 'lucide-react'
import { ActBadge } from './UI.jsx'

export default function SectionCard({ law, onOpen }) {
  return (
    <button onClick={() => onOpen(law.id)} className="card group flex h-full flex-col p-5 text-left transition hover:-translate-y-0.5 hover:border-brass/60">
      <div className="mb-3 flex items-center justify-between">
        <div className="flex items-center gap-2">
          <ActBadge act={law.act} />
          <span className="font-serif text-lg font-semibold">{law.section}</span>
        </div>
        <ArrowUpRight className="h-4 w-4 text-ink-300 transition group-hover:text-brass" />
      </div>
      <h3 className="text-[15px] font-semibold leading-snug">{law.title}</h3>
      <p className="mt-2 line-clamp-3 text-sm text-ink-500">{law.meaning}</p>
      <p className="mt-auto pt-4 text-xs font-medium text-brass-dark">{law.category}</p>
    </button>
  )
}
