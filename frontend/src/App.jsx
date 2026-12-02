import { CheckCircle2 } from 'lucide-react'

export default function App() {
  return (
    <div style={{ display: 'flex', flexDirection: 'column', minHeight: '100vh', width: '100%' }}>
      <header style={{ background: '#172B4D', color: '#FFFFFF', padding: '16px 32px' }}>
        <strong style={{ fontSize: 20, letterSpacing: 0.5 }}>ACIP</strong>
      </header>

      <main style={{ flex: 1, padding: '32px' }}>
        <h1 style={{ margin: 0, color: '#172B4D', fontSize: 28 }}>
          From Resume Creation to Verified Career Readiness.
        </h1>
        <p style={{ color: '#697586', marginTop: 8 }}>
          AI Career Intelligence and Cloud-Based Job Readiness Platform
        </p>
        <p style={{ display: 'flex', alignItems: 'center', gap: 8, color: '#24845A', fontWeight: 600 }}>
          <CheckCircle2 size={20} /> React frontend is running.
        </p>
      </main>
    </div>
  )
}
