import { useState } from 'react'
import { invoke } from '@tauri-apps/api/core'

interface SettingsProps {
  url: string
}

function Settings({ url }: SettingsProps) {
  const [testMessage, setTestMessage] = useState('')
  const [testResult, setTestResult] = useState<string | null>(null)
  const [loading, setLoading] = useState(false)

  const testAI = async () => {
    if (!testMessage.trim()) return
    setLoading(true)
    try {
      const result = await invoke<{ success: boolean; result: { reply: string } }>('test_ai', {
        url,
        message: testMessage
      })
      if (result.success) {
        setTestResult(result.result?.reply || 'No response')
      }
    } catch (e) {
      setTestResult(`Error: ${e}`)
    } finally {
      setLoading(false)
    }
  }

  const testCommand = async (cmd: string) => {
    setLoading(true)
    try {
      const result = await invoke<{ success: boolean; response: { reply: string } }>('send_command', {
        url,
        command: cmd
      })
      if (result.success) {
        setTestResult(result.response?.reply || 'No response')
      }
    } catch (e) {
      setTestResult(`Error: ${e}`)
    } finally {
      setLoading(false)
    }
  }

  return (
    <div>
      <div className="ai-test">
        <h3>Test AI</h3>
        <textarea
          value={testMessage}
          onChange={(e) => setTestMessage(e.target.value)}
          placeholder="Enter a message to test the AI..."
        />
        <div style={{ display: 'flex', gap: '0.5rem' }}>
          <button className="btn btn-primary" onClick={testAI} disabled={loading}>
            {loading ? 'Processing...' : 'Test AI'}
          </button>
          <button className="btn" onClick={() => testCommand('turn on agent')} disabled={loading}>
            Test: Turn On
          </button>
          <button className="btn" onClick={() => testCommand('turn off agent')} disabled={loading}>
            Test: Turn Off
          </button>
          <button className="btn" onClick={() => testCommand('status')} disabled={loading}>
            Test: Status
          </button>
        </div>
        {testResult && (
          <div className="ai-response">
            <h4>Response:</h4>
            <pre>{testResult}</pre>
          </div>
        )}
      </div>

      <div className="table-container">
        <h3>Webhook URLs</h3>
        <p style={{ color: 'var(--text-secondary)', marginBottom: '1rem' }}>
          Use these URLs in your phone automation (Macrodroid/Tasker/Shortcuts):
        </p>
        <table>
          <thead>
            <tr>
              <th>Endpoint</th>
              <th>URL</th>
            </tr>
          </thead>
          <tbody>
            <tr>
              <td>Incoming Call</td>
              <td><code>{url}/incoming-call</code></td>
            </tr>
            <tr>
              <td>Incoming SMS</td>
              <td><code>{url}/incoming-sms</code></td>
            </tr>
            <tr>
              <td>Call Status</td>
              <td><code>{url}/call-status</code></td>
            </tr>
          </tbody>
        </table>
      </div>

      <div className="table-container" style={{ marginTop: '1rem' }}>
        <h3>API Endpoints</h3>
        <table>
          <thead>
            <tr>
              <th>Endpoint</th>
              <th>Method</th>
              <th>Description</th>
            </tr>
          </thead>
          <tbody>
            <tr>
              <td><code>/api/status</code></td>
              <td>GET</td>
              <td>Get agent status</td>
            </tr>
            <tr>
              <td><code>/api/toggle-agent</code></td>
              <td>POST</td>
              <td>Toggle agent on/off</td>
            </tr>
            <tr>
              <td><code>/api/contacts</code></td>
              <td>GET/POST</td>
              <td>List or add contacts</td>
            </tr>
            <tr>
              <td><code>/api/calls</code></td>
              <td>GET</td>
              <td>List recent calls</td>
            </tr>
            <tr>
              <td><code>/api/messages</code></td>
              <td>GET</td>
              <td>List recent messages</td>
            </tr>
            <tr>
              <td><code>/api/chat</code></td>
              <td>POST</td>
              <td>Send chat command</td>
            </tr>
          </tbody>
        </table>
      </div>
    </div>
  )
}

export default Settings
