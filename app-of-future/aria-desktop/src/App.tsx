import { useState, useEffect } from 'react'
import { invoke } from '@tauri-apps/api/core'
import Sidebar from './components/Sidebar'
import Dashboard from './components/Dashboard'
import Contacts from './components/Contacts'
import Calls from './components/Calls'
import Messages from './components/Messages'
import Settings from './components/Settings'
import './styles.css'

type Page = 'dashboard' | 'contacts' | 'calls' | 'messages' | 'settings'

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

function App() {
  const [page, setPage] = useState<Page>('dashboard')
  const [status, setStatus] = useState<AriaStatus | null>(null)
  const [ariaUrl, setAriaUrl] = useState('http://localhost:5000')
  const [loading, setLoading] = useState(false)
  const [error, setError] = useState<string | null>(null)

  const fetchStatus = async () => {
    try {
      const data = await invoke<AriaStatus>('get_status', { url: ariaUrl })
      setStatus(data)
      setError(null)
    } catch (e) {
      setError(`Cannot connect to ARIA at ${ariaUrl}`)
      setStatus(null)
    }
  }

  const toggleAgent = async (enabled: boolean) => {
    setLoading(true)
    try {
      await invoke('toggle_agent', { url: ariaUrl, enabled })
      await fetchStatus()
    } catch (e) {
      setError(`Failed to toggle agent: ${e}`)
    } finally {
      setLoading(false)
    }
  }

  useEffect(() => {
    fetchStatus()
    const interval = setInterval(fetchStatus, 10000)
    return () => clearInterval(interval)
  }, [ariaUrl])

  const renderPage = () => {
    switch (page) {
      case 'dashboard':
        return <Dashboard status={status} onToggle={toggleAgent} loading={loading} />
      case 'contacts':
        return <Contacts url={ariaUrl} />
      case 'calls':
        return <Calls url={ariaUrl} />
      case 'messages':
        return <Messages url={ariaUrl} />
      case 'settings':
        return <Settings url={ariaUrl} />
      default:
        return <Dashboard status={status} onToggle={toggleAgent} loading={loading} />
    }
  }

  return (
    <div className="app">
      <Sidebar 
        currentPage={page} 
        onNavigate={setPage} 
        agentEnabled={status?.agent_enabled ?? false}
      />
      <main className="main-content">
        <header className="header">
          <div className="header-left">
            <h1>ARIA Desktop</h1>
            <span className={`status-badge ${status?.agent_enabled ? 'online' : 'offline'}`}>
              {status?.agent_enabled ? 'ONLINE' : 'OFFLINE'}
            </span>
          </div>
          <div className="header-right">
            <input
              type="text"
              value={ariaUrl}
              onChange={(e) => setAriaUrl(e.target.value)}
              placeholder="ARIA URL"
              className="url-input"
            />
            <button onClick={fetchStatus} className="refresh-btn">Refresh</button>
          </div>
        </header>
        {error && <div className="error-banner">{error}</div>}
        <div className="content">
          {renderPage()}
        </div>
      </main>
    </div>
  )
}

export default App
