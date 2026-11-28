import { useEffect, useState } from 'react'
import BackendStatus from './components/BackendStatus'
import ProjectsPanel from './features/projects/ProjectsPanel'
import { api } from './services/api'
import './App.css'

function App() {
  const [connectionState, setConnectionState] = useState<'checking' | 'connected' | 'disconnected'>('checking')
  const [connectionMessage, setConnectionMessage] = useState('')

  useEffect(() => {
    let isCurrent = true

    api.getHealth()
      .then((health) => {
        if (!isCurrent) return
        if (health.status !== 'ok') {
          throw new Error('The backend responded but did not report a healthy status.')
        }
        setConnectionState('connected')
        setConnectionMessage('')
      })
      .catch((error: unknown) => {
        if (!isCurrent) return
        setConnectionState('disconnected')
        setConnectionMessage(error instanceof Error ? error.message : 'Health check failed.')
      })

    return () => {
      isCurrent = false
    }
  }, [])

  return (
    <main className="studio-shell">
      <div className="studio-heading-row">
        <header>
          <p className="eyebrow">Creative production workspace</p>
          <h1>AI Story Studio</h1>
          <p className="subtitle">
            A modular foundation for stories, characters, scenes and cinematic production.
          </p>
        </header>
        <BackendStatus state={connectionState} message={connectionMessage} />
      </div>

      <ProjectsPanel />

      <section className="foundation-grid" aria-label="Foundation status">
        <article>
          <span className="module-number">01</span>
          <h2>Story workspace</h2>
          <p>Ready for projects, outlines and screenplay content.</p>
        </article>
        <article>
          <span className="module-number">02</span>
          <h2>Local foundation</h2>
          <p>FastAPI and SQLite are connected for future modules.</p>
        </article>
        <article>
          <span className="module-number">03</span>
          <h2>Provider-ready</h2>
          <p>AI integrations remain optional and replaceable.</p>
        </article>
      </section>
    </main>
  )
}

export default App
