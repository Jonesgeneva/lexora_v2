// Small wrapper around fetch. Every page talks to the FastAPI backend through this file.
const BASE = import.meta.env.VITE_API_URL || ''

async function request(path, options) {
  let res
  try {
    res = await fetch(BASE + path, options)
  } catch {
    throw new Error('Cannot reach the Lexora server. Is the backend running on port 8000?')
  }
  let data = null
  try { data = await res.json() } catch { /* empty body */ }
  if (!res.ok) {
    const d = data?.detail
    const msg = Array.isArray(d) ? d.map((x) => x.msg).join('. ') : d
    throw new Error(msg || `Request failed (${res.status})`)
  }
  return data
}

const json = (body) => ({ method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify(body) })

export const api = {
  stats: () => request('/api/stats'),
  ask: (question, history) => request('/api/ask', json({ question, history })),
  suggestions: () => request('/api/suggestions'),
  laws: ({ q = '', act = '', category = '' } = {}) =>
    request(`/api/laws?${new URLSearchParams({ q, ...(act && { act }), ...(category && { category }) })}`),
  law: (id) => request(`/api/laws/${id}`),
  glossary: (q = '') => request(`/api/glossary?q=${encodeURIComponent(q)}`),
  samples: () => request('/api/samples'),
  analyze: ({ file, text, docType }) => {
    const fd = new FormData()
    if (file) fd.append('file', file)
    else fd.append('text', text)
    if (docType) fd.append('doc_type', docType)
    return request('/api/documents/analyze', { method: 'POST', body: fd })
  },
  predict: (facts, role) => request('/api/predict', json({ facts, role })),
}
