import { describe, it, expect, vi, beforeEach } from 'vitest'
import { render, screen, waitFor, fireEvent } from '@testing-library/react'
import { MemoryRouter } from 'react-router-dom'
import App from './App.jsx'
import { api } from './api.js'

const LAW = { id: 'ipc-420', act: 'IPC', act_name: 'Indian Penal Code, 1860', section: '420', title: 'Cheating', category: 'Criminal',
  meaning: 'Cheating a person by deception.', punishment: 'Up to 7 years and fine.', example: 'A fake job offer.', related: [] }

const renderAt = (path) => render(<MemoryRouter initialEntries={[path]}><App /></MemoryRouter>)

beforeEach(() => {
  sessionStorage.clear()
  vi.spyOn(api, 'stats').mockResolvedValue({ sections: 84, acts: 15, glossary_terms: 32 })
  vi.spyOn(api, 'laws').mockResolvedValue({ count: 1, items: [LAW], acts: { IPC: 'Indian Penal Code, 1860' }, categories: ['Criminal'] })
  vi.spyOn(api, 'law').mockResolvedValue({ ...LAW, related_items: [] })
  vi.spyOn(api, 'samples').mockResolvedValue({ items: [] })
})

describe('Lexora app', () => {
  it('shows navigation and the live stats on the home page', async () => {
    renderAt('/')
    expect(screen.getAllByRole('link', { name: /law sheet/i }).length).toBeGreaterThan(0)
    expect(await screen.findByText('84')).toBeInTheDocument()
  })

  it('lists sections and opens the Go-Through Sheet', async () => {
    renderAt('/laws')
    fireEvent.click(await screen.findByText('Cheating'))
    expect(await screen.findByText('Easy meaning')).toBeInTheDocument()
    expect(screen.getByText('Up to 7 years and fine.')).toBeInTheDocument()
  })

  it('Ask page sends a question and renders the answer with sources', async () => {
    const ask = vi.spyOn(api, 'ask').mockResolvedValue({ answer: 'IPC 420 is cheating.', sources: [LAW], suggestions: [], disclaimer: 'Info only.' })
    renderAt('/ask')
    fireEvent.change(screen.getByLabelText('Your question'), { target: { value: 'what is 420' } })
    fireEvent.click(screen.getByRole('button', { name: /send/i }))
    expect(await screen.findByText('IPC 420 is cheating.')).toBeInTheDocument()
    expect(ask).toHaveBeenCalledWith('what is 420', [])
    expect(screen.getByText('Sources')).toBeInTheDocument()
  })

  it('Ask page shows a readable error when the server is down', async () => {
    vi.spyOn(api, 'ask').mockRejectedValue(new Error('Cannot reach the Lexora server.'))
    renderAt('/ask')
    fireEvent.change(screen.getByLabelText('Your question'), { target: { value: 'what is bail' } })
    fireEvent.click(screen.getByRole('button', { name: /send/i }))
    expect(await screen.findByRole('alert')).toHaveTextContent('Cannot reach the Lexora server.')
  })

  it('Case Insight validates short input without calling the API', async () => {
    const predict = vi.spyOn(api, 'predict')
    renderAt('/insight')
    fireEvent.change(screen.getByLabelText('Facts of the case'), { target: { value: 'too short' } })
    fireEvent.click(screen.getByRole('button', { name: /assess my case/i }))
    expect(await screen.findByRole('alert')).toHaveTextContent(/at least 8 words/i)
    expect(predict).not.toHaveBeenCalled()
  })

  it('Documents page rejects unsupported files', async () => {
    renderAt('/documents')
    const input = screen.getByLabelText('Upload document')
    fireEvent.change(input, { target: { files: [new File(['x'], 'virus.exe')] } })
    await waitFor(() => expect(screen.getByRole('alert')).toHaveTextContent(/\.pdf, \.docx or \.txt/))
  })
})
