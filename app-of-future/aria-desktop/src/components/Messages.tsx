import { useState, useEffect } from 'react'
import { invoke } from '@tauri-apps/api/core'

interface Message {
  id: number
  sender_number: string
  sender_name: string
  body: string
  ai_reply: string
  classification: string
  created_at: string
  blocked: boolean
  emergency: boolean
}

interface MessagesProps {
  url: string
}

function Messages({ url }: MessagesProps) {
  const [messages, setMessages] = useState<Message[]>([])
  const [loading, setLoading] = useState(true)

  const fetchMessages = async () => {
    try {
      const data = await invoke<Message[]>('get_messages', { url, limit: 50 })
      setMessages(data)
    } catch (e) {
      console.error('Failed to fetch messages:', e)
    } finally {
      setLoading(false)
    }
  }

  useEffect(() => {
    fetchMessages()
  }, [url])

  const getClassificationClass = (msg: Message) => {
    if (msg.blocked) return 'status-blocked'
    if (msg.emergency) return 'status-emergency'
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
    return <div className="empty-state">Loading messages...</div>
  }

  return (
    <div>
      <div className="table-container">
        <table>
          <thead>
            <tr>
              <th>ID</th>
              <th>From</th>
              <th>Name</th>
              <th>Message</th>
              <th>AI Reply</th>
              <th>Classification</th>
              <th>Time</th>
            </tr>
          </thead>
          <tbody>
            {messages.length === 0 ? (
              <tr>
                <td colSpan={7} style={{ textAlign: 'center' }}>No messages found</td>
              </tr>
            ) : (
              messages.map((msg) => (
                <tr key={msg.id}>
                  <td>{msg.id}</td>
                  <td>{msg.sender_number}</td>
                  <td>{msg.sender_name || '-'}</td>
                  <td>{msg.body}</td>
                  <td>{msg.ai_reply || '-'}</td>
                  <td className={getClassificationClass(msg)}>{msg.classification}</td>
                  <td>{formatDate(msg.created_at)}</td>
                </tr>
              ))
            )}
          </tbody>
        </table>
      </div>
    </div>
  )
}

export default Messages
