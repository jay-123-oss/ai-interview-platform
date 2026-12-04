import { render, screen } from '@testing-library/react'
import App from '../App'

describe('Navigation', () => {
  beforeEach(() => {
    global.fetch = jest.fn()
    ;(global.fetch.mockResolvedValueOnce({ ok: true, json: () => Promise.resolve({ user: { id: '1', email: 'test@test.com', full_name: 'Test User' } }) }))
  })

  it('renders navigation bar', () => {
    render(<App />)
    const nav = screen.getByRole('navigation')
    expect(nav).toBeInTheDocument()
    expect(screen.getByText('Interview Platform')).toBeInTheDocument()
  })

  it('shows user menu when logged in', () => {
    render(<App />)
    expect(screen.getByText('Profile')).toBeInTheDocument()
    expect(screen.getByText('Dashboard')).toBeInTheDocument()
    expect(screen.getByText('Evaluation')).toBeInTheDocument()
    expect(screen.getByText('Logout')).toBeInTheDocument()
  })

  it('shows login button when not logged in', () => {
    render(<App />)
    expect(screen.getByText('Login with Email')).toBeInTheDocument()
  })
})
