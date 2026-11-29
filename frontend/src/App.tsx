import { useEffect, useState } from 'react'
import StoryDashboard from './features/StoryDashboard'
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

  return <StoryDashboard connectionState={connectionState} connectionMessage={connectionMessage} />
}

export default App
