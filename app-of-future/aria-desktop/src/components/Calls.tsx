import { useState, useEffect } from 'react'
import { invoke } from '@tauri-apps/api/core'

interface Call {
  id: number
  caller_number: string
  caller_name: string
  status: string
  started_at: string
  ai_summary: string
  blocked: boolean
  emergency: boolean
}

interface CallsProps {
  url: string
}

function Calls({ url }: CallsProps) {
  const [calls, setCalls] = useState<Call[]>([])
  const [loading, setLoading] = useState(true)

  const fetchCalls = async () => {
    try {
      const data = await invoke<Call[]>('get_calls', { url, limit: 50 })
      setCalls(data)
    } catch (e) {
      console.error('Failed to fetch calls:', e)
    } finally {
      setLoading(false)
    }
  }

  useEffect(() => {
    fetchCalls()
  }, [url])

  const getStatusClass = (call: Call) => {
    if (call.blocked) return 'status-blocked'
    if (call.emergency) return 'status-emergency'
    return 'status-normal'
  }

  const formatDate = (dateStr: string) => {
    try {
      return new Date(dateStr).toLocaleString()
    } catch {
      return dateStr
    }
  }

  if (loading) {
    return <div className="empty-state">Loading calls...</div>
  }

  return (
    <div>
      <div className="table-container">
        <table>
          <thead>
            <tr>
              <th>ID</th>
              <th>Caller</th>
              <th>Name</th>
              <th>Status</th>
              <th>Time</th>
              <th>Summary</th>
            </tr>
          </thead>
          <tbody>
            {calls.length === 0 ? (
              <tr>
                <td colSpan={6} style={{ textAlign: 'center' }}>No calls found</td>
              </tr>
            ) : (
              calls.map((call) => (
                <tr key={call.id}>
                  <td>{call.id}</td>
                  <td>{call.caller_number}</td>
                  <td>{call.caller_name || '-'}</td>
                  <td className={getStatusClass(call)}>{call.status}</td>
                  <td>{formatDate(call.started_at)}</td>
                  <td>{call.ai_summary || '-'}</td>
                </tr>
              ))
            )}
          </tbody>
        </table>
      </div>
    </div>
  )
}

export default Calls
