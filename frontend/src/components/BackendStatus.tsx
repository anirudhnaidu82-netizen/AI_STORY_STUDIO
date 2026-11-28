type ConnectionState = 'checking' | 'connected' | 'disconnected'

interface BackendStatusProps {
  state: ConnectionState
  message?: string
}

const statusLabels: Record<ConnectionState, string> = {
  checking: 'Checking backend',
  connected: 'Backend connected',
  disconnected: 'Backend unavailable',
}

function BackendStatus({ state, message }: BackendStatusProps) {
  return (
    <aside className={`backend-status backend-status--${state}`} role="status" aria-live="polite">
      <span className="backend-status__indicator" aria-hidden="true" />
      <span>
        <strong>{statusLabels[state]}</strong>
        {message && <small>{message}</small>}
      </span>
    </aside>
  )
}

export default BackendStatus
