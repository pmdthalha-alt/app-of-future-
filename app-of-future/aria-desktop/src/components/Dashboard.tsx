interface AriaStatus {
  status: string
  agent_enabled: boolean
  mode: string
  stats: {
    calls_total: number
    messages_total: number
    contacts_total: number
    blocked_calls: number
    blocked_messages: number
    emergencies: number
  }
}

interface DashboardProps {
  status: AriaStatus | null
  onToggle: (enabled: boolean) => void
  loading: boolean
}

function Dashboard({ status, onToggle, loading }: DashboardProps) {
  if (!status) {
    return (
      <div className="empty-state">
        <p>Connect to ARIA server to view dashboard</p>
      </div>
    )
  }

  const stats = status.stats

  return (
    <div>
      <div className="toggle-section">
        <h3>Agent Control</h3>
        <button
          className={`toggle-btn ${status.agent_enabled ? 'on' : 'off'}`}
          onClick={() => onToggle(!status.agent_enabled)}
          disabled={loading}
        >
          {loading ? 'Processing...' : status.agent_enabled ? 'Turn OFF' : 'Turn ON'}
        </button>
        <p style={{ marginTop: '0.75rem', color: 'var(--text-secondary)' }}>
          Mode: {status.mode}
        </p>
      </div>

      <div className="dashboard-grid">
        <div className="stat-card">
          <h3>Total Calls</h3>
          <div className="value">{stats.calls_total}</div>
        </div>
        <div className="stat-card">
          <h3>Total Messages</h3>
          <div className="value">{stats.messages_total}</div>
        </div>
        <div className="stat-card">
          <h3>Contacts</h3>
          <div className="value">{stats.contacts_total}</div>
        </div>
        <div className="stat-card">
          <h3>Blocked</h3>
          <div className="value danger">{stats.blocked_calls + stats.blocked_messages}</div>
        </div>
        <div className="stat-card">
          <h3>Emergencies</h3>
          <div className="value warning">{stats.emergencies}</div>
        </div>
      </div>
    </div>
  )
}

export default Dashboard
