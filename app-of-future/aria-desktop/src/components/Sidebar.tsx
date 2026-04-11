type Page = 'dashboard' | 'contacts' | 'calls' | 'messages' | 'settings'

interface SidebarProps {
  currentPage: Page
  onNavigate: (page: Page) => void
  agentEnabled: boolean
}

function Sidebar({ currentPage, onNavigate, agentEnabled }: SidebarProps) {
  const navItems: { id: Page; label: string; icon: string }[] = [
    { id: 'dashboard', label: 'Dashboard', icon: '📊' },
    { id: 'contacts', label: 'Contacts', icon: '👥' },
    { id: 'calls', label: 'Calls', icon: '📞' },
    { id: 'messages', label: 'Messages', icon: '💬' },
    { id: 'settings', label: 'Settings', icon: '⚙️' },
  ]

  return (
    <aside className="sidebar">
      <div className="sidebar-header">
        <h2>🤖 ARIA</h2>
      </div>
      <nav>
        {navItems.map((item) => (
          <div
            key={item.id}
            className={`nav-item ${currentPage === item.id ? 'active' : ''}`}
            onClick={() => onNavigate(item.id)}
          >
            <span>{item.icon}</span>
            <span>{item.label}</span>
          </div>
        ))}
      </nav>
      <div style={{ marginTop: 'auto', padding: '1rem' }}>
        <div style={{ 
          padding: '0.75rem', 
          borderRadius: '8px',
          background: agentEnabled ? 'var(--success)' : 'var(--danger)',
          textAlign: 'center',
          fontWeight: 600
        }}>
          Agent {agentEnabled ? 'ON' : 'OFF'}
        </div>
      </div>
    </aside>
  )
}

export default Sidebar
