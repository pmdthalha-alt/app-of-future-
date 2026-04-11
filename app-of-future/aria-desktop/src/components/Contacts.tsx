import { useState, useEffect } from 'react'
import { invoke } from '@tauri-apps/api/core'

interface Contact {
  id: number
  name: string
  phone: string
  category: string
  notes: string
}

interface ContactsProps {
  url: string
}

function Contacts({ url }: ContactsProps) {
  const [contacts, setContacts] = useState<Contact[]>([])
  const [loading, setLoading] = useState(true)
  const [newContact, setNewContact] = useState({ name: '', phone: '', category: 'known', notes: '' })

  const fetchContacts = async () => {
    try {
      const data = await invoke<Contact[]>('get_contacts', { url })
      setContacts(data)
    } catch (e) {
      console.error('Failed to fetch contacts:', e)
    } finally {
      setLoading(false)
    }
  }

  const addContact = async () => {
    if (!newContact.name || !newContact.phone) return
    try {
      await invoke('add_contact', {
        url,
        name: newContact.name,
        phone: newContact.phone,
        category: newContact.category,
        notes: newContact.notes
      })
      setNewContact({ name: '', phone: '', category: 'known', notes: '' })
      fetchContacts()
    } catch (e) {
      console.error('Failed to add contact:', e)
    }
  }

  const deleteContact = async (id: number) => {
    try {
      await invoke('delete_contact', { url, id })
      fetchContacts()
    } catch (e) {
      console.error('Failed to delete contact:', e)
    }
  }

  useEffect(() => {
    fetchContacts()
  }, [url])

  if (loading) {
    return <div className="empty-state">Loading contacts...</div>
  }

  return (
    <div>
      <div className="form-group" style={{ display: 'flex', gap: '1rem', alignItems: 'flex-end' }}>
        <div style={{ flex: 1 }}>
          <label>Name</label>
          <input
            type="text"
            value={newContact.name}
            onChange={(e) => setNewContact({ ...newContact, name: e.target.value })}
            placeholder="Contact name"
          />
        </div>
        <div style={{ flex: 1 }}>
          <label>Phone</label>
          <input
            type="text"
            value={newContact.phone}
            onChange={(e) => setNewContact({ ...newContact, phone: e.target.value })}
            placeholder="Phone number"
          />
        </div>
        <div style={{ flex: 1 }}>
          <label>Category</label>
          <select
            value={newContact.category}
            onChange={(e) => setNewContact({ ...newContact, category: e.target.value })}
          >
            <option value="known">Known</option>
            <option value="vip">VIP</option>
            <option value="blocked">Blocked</option>
          </select>
        </div>
        <button className="btn btn-primary" onClick={addContact}>Add Contact</button>
      </div>

      <div className="table-container">
        <table>
          <thead>
            <tr>
              <th>ID</th>
              <th>Name</th>
              <th>Phone</th>
              <th>Category</th>
              <th>Notes</th>
              <th>Actions</th>
            </tr>
          </thead>
          <tbody>
            {contacts.length === 0 ? (
              <tr>
                <td colSpan={6} style={{ textAlign: 'center' }}>No contacts found</td>
              </tr>
            ) : (
              contacts.map((contact) => (
                <tr key={contact.id}>
                  <td>{contact.id}</td>
                  <td>{contact.name}</td>
                  <td>{contact.phone}</td>
                  <td>{contact.category}</td>
                  <td>{contact.notes}</td>
                  <td>
                    <button className="btn btn-danger" onClick={() => deleteContact(contact.id)}>
                      Delete
                    </button>
                  </td>
                </tr>
              ))
            )}
          </tbody>
        </table>
      </div>
    </div>
  )
}

export default Contacts
