import { useState } from 'react'
import { NavLink, Link } from 'react-router-dom'
import { Menu, X } from 'lucide-react'
import { Logo } from './UI.jsx'

const links = [
  { to: '/ask', label: 'Ask Lexora' },
  { to: '/laws', label: 'Law Sheet' },
  { to: '/documents', label: 'Documents' },
  { to: '/insight', label: 'Case Insight' },
  { to: '/about', label: 'How it works' },
]

export default function Layout({ children }) {
  const [open, setOpen] = useState(false)
  const cls = ({ isActive }) =>
    `rounded-md px-3 py-2 text-sm font-medium transition ${isActive ? 'bg-ink text-white' : 'text-ink-700 hover:bg-ink/5'}`
  return (
    <div className="flex min-h-screen flex-col">
      <header className="sticky top-0 z-30 border-b border-ink/10 bg-paper/90 backdrop-blur">
        <div className="mx-auto flex h-16 max-w-6xl items-center justify-between px-4 sm:px-6">
          <Link to="/" aria-label="Lexora home"><Logo /></Link>
          <nav className="hidden items-center gap-1 md:flex" aria-label="Main">
            {links.map((l) => <NavLink key={l.to} to={l.to} className={cls}>{l.label}</NavLink>)}
          </nav>
          <button className="rounded-md p-2 md:hidden" onClick={() => setOpen(!open)} aria-label="Toggle menu" aria-expanded={open}>
            {open ? <X /> : <Menu />}
          </button>
        </div>
        {open && (
          <nav className="flex flex-col gap-1 border-t border-ink/10 px-4 py-3 md:hidden" aria-label="Mobile">
            {links.map((l) => <NavLink key={l.to} to={l.to} className={cls} onClick={() => setOpen(false)}>{l.label}</NavLink>)}
          </nav>
        )}
      </header>
      <main className="flex-1">{children}</main>
      <footer className="mt-16 bg-ink text-ink-300">
        <div className="mx-auto flex max-w-6xl flex-col gap-3 px-4 py-8 text-sm sm:px-6 md:flex-row md:items-center md:justify-between">
          <Logo light />
          <p className="max-w-xl text-xs leading-relaxed">
            Lexora is an educational project. Information may be out of date or incomplete and is not legal advice.
            Consult a qualified advocate for your situation.
          </p>
        </div>
      </footer>
    </div>
  )
}
