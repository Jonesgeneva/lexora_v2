import { useEffect, useRef, useState } from 'react'
import { Link } from 'react-router-dom'
import { ChevronDown, Mic, RotateCcw, Send, Volume2 } from 'lucide-react'
import { api } from '../api.js'
import { ActBadge, ErrorBox, PageHeader } from '../components/UI.jsx'

const STORE = 'lexora-chat'
const load = () => { try { return JSON.parse(sessionStorage.getItem(STORE)) || [] } catch { return [] } }
const save = (m) => { try { sessionStorage.setItem(STORE, JSON.stringify(m.slice(-30))) } catch { /* storage unavailable */ } }

const STARTERS = [
  'What is the punishment for cheating under section 420?',
  'My cheque bounced. What should I do?',
  'How do I file a consumer complaint?',
  'What is anticipatory bail?',
  'What notice must a landlord give to evict a tenant?',
  'Explain BNS 103',
]

function Source({ s }) {
  const [open, setOpen] = useState(false)
  return (
    <div className="rounded-xl border border-ink/10 bg-paper/60">
      <button className="flex w-full items-center gap-2 px-3 py-2 text-left text-sm" onClick={() => setOpen(!open)} aria-expanded={open}>
        <ActBadge act={s.act} />
        <span className="font-semibold">{s.section}</span>
        <span className="line-clamp-1 flex-1 text-ink-500">{s.title}</span>
        <ChevronDown className={`h-4 w-4 shrink-0 transition ${open ? 'rotate-180' : ''}`} />
      </button>
      {open && (
        <div className="space-y-2 border-t border-ink/10 px-3 py-3 text-sm">
          <p>{s.meaning}</p>
          <p><span className="font-semibold">Punishment: </span>{s.punishment}</p>
          <Link to={`/laws?id=${s.id}`} className="inline-block text-xs font-medium text-brass-dark underline">Open full sheet</Link>
        </div>
      )}
    </div>
  )
}

function Bubble({ m, onFollow }) {
  if (m.role === 'user') {
    return <div className="rise ml-auto w-fit max-w-[88%] rounded-2xl rounded-br-md bg-ink px-4 py-2.5 text-sm text-white">{m.content}</div>
  }
  const speak = () => {
    if (!('speechSynthesis' in window)) return
    window.speechSynthesis.cancel()
    window.speechSynthesis.speak(new SpeechSynthesisUtterance(m.content))
  }
  return (
    <div className="rise max-w-[95%]">
      <div className="card rounded-bl-md p-4">
        <div className="space-y-2 whitespace-pre-line text-sm leading-relaxed">{m.content}</div>
        {m.sources?.length > 0 && (
          <div className="mt-4 space-y-2">
            <p className="label">Sources</p>
            {m.sources.map((s) => <Source key={s.id} s={s} />)}
          </div>
        )}
        <div className="mt-3 flex items-center justify-between gap-3">
          <p className="text-[11px] text-ink-500">{m.disclaimer}</p>
          {'speechSynthesis' in window && (
            <button onClick={speak} className="shrink-0 rounded-md p-1.5 text-ink-500 hover:bg-ink/5" aria-label="Read answer aloud"><Volume2 className="h-4 w-4" /></button>
          )}
        </div>
      </div>
      {m.suggestions?.length > 0 && (
        <div className="mt-2 flex flex-wrap gap-2">
          {m.suggestions.map((s) => (
            <button key={s} onClick={() => onFollow(s)} className="rounded-full border border-brass/40 bg-white px-3 py-1 text-xs font-medium text-brass-dark hover:bg-brass-light/50">{s}</button>
          ))}
        </div>
      )}
    </div>
  )
}

export default function Ask() {
  const [messages, setMessages] = useState(load)
  const [input, setInput] = useState('')
  const [busy, setBusy] = useState(false)
  const [error, setError] = useState('')
  const [listening, setListening] = useState(false)
  const endRef = useRef(null)
  const Speech = typeof window !== 'undefined' && (window.SpeechRecognition || window.webkitSpeechRecognition)

  useEffect(() => { save(messages); endRef.current?.scrollIntoView({ behavior: 'smooth', block: 'end' }) }, [messages, busy])

  async function send(text) {
    const q = (text ?? input).trim()
    if (q.length < 2 || busy) return
    setError(''); setInput(''); setBusy(true)
    const history = messages.slice(-6).map((m) => ({ role: m.role, content: m.content.slice(0, 1500) }))
    setMessages((m) => [...m, { role: 'user', content: q }])
    try {
      const r = await api.ask(q, history)
      setMessages((m) => [...m, { role: 'assistant', content: r.answer, sources: r.sources, suggestions: r.suggestions, disclaimer: r.disclaimer }])
    } catch (e) {
      setError(e.message)
    } finally {
      setBusy(false)
    }
  }

  function listen() {
    if (!Speech) return
    const rec = new Speech()
    rec.lang = 'en-IN'
    rec.onresult = (e) => setInput(e.results[0][0].transcript)
    rec.onend = () => setListening(false)
    rec.onerror = () => setListening(false)
    setListening(true)
    rec.start()
  }

  return (
    <div className="mx-auto flex max-w-3xl flex-col px-4 pb-6 pt-10 sm:px-6" style={{ minHeight: 'calc(100vh - 4rem)' }}>
      <div className="flex items-start justify-between gap-4">
        <PageHeader eyebrow="Ask Lexora" title="Ask about any Indian law">
          Type a question or a section number such as "section 302 IPC" or "BNS 103".
        </PageHeader>
        {messages.length > 0 && (
          <button className="btn-ghost shrink-0" onClick={() => { setMessages([]); setError('') }}><RotateCcw className="h-4 w-4" /> New chat</button>
        )}
      </div>

      <div className="flex-1 space-y-4" aria-live="polite">
        {messages.length === 0 && (
          <div className="grid gap-2 sm:grid-cols-2">
            {STARTERS.map((s) => (
              <button key={s} onClick={() => send(s)} className="card p-4 text-left text-sm transition hover:border-brass/60">{s}</button>
            ))}
          </div>
        )}
        {messages.map((m, i) => <Bubble key={i} m={m} onFollow={send} />)}
        {busy && (
          <div className="card flex w-fit gap-1.5 px-4 py-3" role="status" aria-label="Lexora is thinking">
            <span className="dot h-2 w-2 rounded-full bg-ink-500" /><span className="dot h-2 w-2 rounded-full bg-ink-500" /><span className="dot h-2 w-2 rounded-full bg-ink-500" />
          </div>
        )}
        <ErrorBox message={error} />
        <div ref={endRef} />
      </div>

      <form className="sticky bottom-4 mt-6 flex items-center gap-2 rounded-2xl border border-ink/15 bg-white p-2 shadow-card" onSubmit={(e) => { e.preventDefault(); send() }}>
        <label htmlFor="q" className="sr-only">Your question</label>
        <input id="q" className="flex-1 bg-transparent px-3 py-2 text-sm outline-none placeholder:text-ink-500" placeholder="Ask a legal question..." value={input} maxLength={1000} onChange={(e) => setInput(e.target.value)} />
        {Speech && (
          <button type="button" onClick={listen} className={`rounded-lg p-2.5 ${listening ? 'bg-bad text-white' : 'text-ink-500 hover:bg-ink/5'}`} aria-label={listening ? 'Listening' : 'Speak your question'}><Mic className="h-4 w-4" /></button>
        )}
        <button className="btn-primary" disabled={busy || input.trim().length < 2}><Send className="h-4 w-4" /><span className="hidden sm:inline">Send</span></button>
      </form>
    </div>
  )
}
