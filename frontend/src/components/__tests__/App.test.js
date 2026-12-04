import { render, screen } from '@testing-library/react'
import App from '../App'

describe('App Component', () => {
  beforeEach(() => {
    global.fetch = jest.fn()
    ;(global.fetch.mockResolvedValueOnce({ ok: true, json: () => Promise.resolve({ user: { id: '1', email: 'test@test.com' } }) }))
    ;(global.fetch.mockResolvedValueOnce({ ok: true, json: () => Promise.resolve({ profile: { user: { id: '1', email: 'test@test.com', full_name: 'Test User' } } }) }))
    ;(global.fetch.mockResolvedValueOnce({ ok: true, json: () => Promise.resolve({ score: 85, technical_correctness: 0.9, conceptual_depth: 0.8, communication_quality: 0.7 }) }))
  })

  it('renders the app without crashing', () => {
    render(<App />)
    expect(screen.getByText('Interview Platform')).toBeInTheDocument()
  })

  it('shows login step on initial render', () => {
    render(<App />)
    expect(screen.getByText('Sign in')).toBeInTheDocument()
  })

  it('has navigation bar', () => {
    render(<App />)
    expect(screen.getByRole('navigation')).toBeInTheDocument()
  })

  it('has evaluation history section', () => {
    render(<App />)
    expect(screen.getByText('Evaluation History')).toBeInTheDocument()
  })
})
