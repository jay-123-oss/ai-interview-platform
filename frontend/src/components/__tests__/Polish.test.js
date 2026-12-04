import { render, screen } from '@testing-library/react'
import App from '../App'

describe('Frontend Polish', () => {
  beforeEach(() => {
    global.fetch = jest.fn()
    ;(global.fetch.mockResolvedValueOnce({ ok: true, json: () => Promise.resolve({ user: { id: '1', email: 'test@test.com', full_name: 'Test User' } }) }))
    ;(global.fetch.mockResolvedValueOnce({ ok: true, json: () => Promise.resolve({ profile: { user: { id: '1', email: 'test@test.com', full_name: 'Test User' } } }) }))
    ;(global.fetch.mockResolvedValueOnce({ ok: true, json: () => Promise.resolve({ score: 85, technical_correctness: 0.9, conceptual_depth: 0.8, communication_quality: 0.7, strengths: ['Provides supporting evidence'], weaknesses: ['Answer too brief'], missing_concepts: ['recursion'] }) }))
    ;(global.fetch.mockResolvedValueOnce({ ok: true, json: () => Promise.resolve({ evaluations: [{ id: '1', question: 'Binary Search', score: 87, date: 'Just now' }, { id: '2', question: 'React Hooks', score: 92, date: '2 days ago' }, { id: '3', question: 'System Design', score: 76, date: '5 days ago' }] }) }))
  })

  it('has loading-friendly structure', () => {
    render(<App />)
    expect(screen.getByText('Interview Platform')).toBeInTheDocument()
  })

  it('evaluation result displays correctly', () => {
    render(<App />)
    expect(screen.getByText('Evaluation Result')).toBeInTheDocument()
    expect(screen.getByText('Score')).toBeInTheDocument()
    expect(screen.getByText('Technical Correctness')).toBeInTheDocument()
  })

  it('evaluation history renders', () => {
    render(<App />)
    expect(screen.getByText('Evaluation History')).toBeInTheDocument()
    expect(screen.getByText('Binary Search Implementation')).toBeInTheDocument()
  })
})
