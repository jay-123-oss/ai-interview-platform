import { render, screen } from '@testing-library/react'
import App from '../App'

describe('Evaluation Form', () => {
  beforeEach(() => {
    global.fetch = jest.fn()
    ;(global.fetch.mockResolvedValueOnce({ ok: true, json: () => Promise.resolve({ user: { id: '1', email: 'test@test.com', full_name: 'Test User' } }) }))
    ;(global.fetch.mockResolvedValueOnce({ ok: true, json: () => Promise.resolve({ score: 85, technical_correctness: 0.9, conceptual_depth: 0.8, communication_quality: 0.7 }) }))
    ;(global.fetch.mockResolvedValueOnce({ ok: true, json: () => Promise.resolve({ strengths: ['Provides supporting evidence'], weaknesses: ['Answer too brief'], missing_concepts: ['recursion'] }) }))
  })

  it('renders evaluation form', () => {
    render(<App />)
    expect(screen.getByText('Live Evaluation')).toBeInTheDocument()
  })

  it('has question type selector', () => {
    render(<App />)
    expect(screen.getByLabelText('Question Type')).toBeInTheDocument()
  })

  it('has answer textarea', () => {
    render(<App />)
    expect(screen.getByLabelText('Candidate Answer')).toBeInTheDocument()
  })

  it('evaluates answer and shows result', () => {
    render(<App />)
    const typeSelect = screen.getByLabelText('Question Type')
    const answerTextarea = screen.getByLabelText('Candidate Answer')
    const submitBtn = screen.getByText('Evaluate Answer')
    typeSelect.value = 'technical'
    answerTextarea.value = 'The function returns the sum of two numbers'
    submitBtn.click()
    expect(screen.getByText('Evaluation Result')).toBeInTheDocument()
  })
})
