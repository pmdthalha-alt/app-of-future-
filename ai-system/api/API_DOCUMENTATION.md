# AI System API Documentation

Complete API documentation for the AI System.

## Base URL

```
http://localhost:5000/api/v1
```

## Authentication

Most endpoints require authentication via Bearer token:

```
Authorization: Bearer <your_token>
```

## Endpoints

### Health & Info

#### GET /health
Check system health status.

**Response:**
```json
{
  "status": "healthy",
  "timestamp": "2024-01-01T00:00:00",
  "version": "1.0.0",
  "uptime": 3600,
  "components": {
    "brain": "ok",
    "memory": "ok",
    "model": "ok"
  }
}
```

#### GET /info
Get API information and available endpoints.

#### GET /docs
Get OpenAPI documentation.

---

### Chat

#### POST /chat
Send a message to the AI and get a response.

**Request Body:**
```json
{
  "message": "Hello, how are you?",
  "conversation_id": "optional-uuid",
  "user_id": "optional-user-id",
  "context": {}
}
```

**Response:**
```json
{
  "success": true,
  "response": "I'm doing great, thanks for asking!",
  "message": "Hello, how are you?",
  "conversation_id": "uuid",
  "timestamp": "2024-01-01T00:00:00"
}
```

#### POST /chat/stream
Stream AI response using Server-Sent Events.

---

### Conversations

#### GET /conversations
List all conversations with pagination.

**Query Parameters:**
- `limit` (int): Number of results (default: 10)
- `offset` (int): Offset for pagination (default: 0)
- `user_id` (string): Filter by user ID

**Response:**
```json
{
  "conversations": [],
  "total": 0,
  "limit": 10,
  "offset": 0
}
```

#### GET /conversations/<id>
Get specific conversation by ID.

#### DELETE /conversations/<id>
Delete a conversation.

#### GET /conversations/<id>/messages
Get messages for a conversation.

---

### Memory

#### GET /memory
Get memory statistics.

**Response:**
```json
{
  "total_conversations": 0,
  "memory_categories": 4,
  "total_contacts": 0,
  "memory_details": {}
}
```

#### POST /memory/search
Search memory entries.

**Request Body:**
```json
{
  "query": "search term",
  "limit": 10
}
```

#### GET /memory/<category>
Get memory entries by category.

#### PUT /memory/<category>/<key>
Save a memory entry.

**Request Body:**
```json
{
  "value": "memory value"
}
```

#### DELETE /memory/<category>/<key>
Delete a memory entry.

---

### Voice

#### POST /voice/speak
Convert text to speech.

**Request Body:**
```json
{
  "text": "Hello world",
  "voice_id": "optional-voice-id",
  "speed": 1.0
}
```

#### POST /voice/listen
Convert audio file to text.

**Form Data:**
- `audio`: Audio file (multipart/form-data)
- `language`: Language code (default: en)

#### GET /voice/voices
Get list of available voices.

---

### Personality

#### GET /personality
Get current personality configuration.

**Response:**
```json
{
  "traits": ["Talk like a teenager.", ...],
  "rules": [{"type": "ignore", "value": "..."}],
  "default_tone": "casual"
}
```

#### PUT /personality
Update personality traits.

**Request Body:**
```json
{
  "traits": ["New trait 1", "New trait 2"],
  "rules": [{"type": "tone", "value": "respectful"}]
}
```

---

### Models

#### GET /models
Get available and current models.

#### POST /models/switch
Switch to a different model.

**Request Body:**
```json
{
  "model_name": "distilgpt2"
}
```

#### POST /models/load
Load a model from path.

**Request Body:**
```json
{
  "model_path": "./models/weights"
}
```

---

### Admin

#### GET /stats
Get comprehensive system statistics.

#### GET /logs
Get system logs.

**Query Parameters:**
- `limit` (int): Number of log entries
- `level` (string): Log level filter

#### POST /backup
Create system backup.

**Response:**
```json
{
  "success": true,
  "backup_file": "./backups/backup_20240101_120000.json",
  "size": 1024
}
```

#### POST /restore
Restore from backup.

**Request Body:**
```json
{
  "backup_file": "./backups/backup_20240101_120000.json"
}
```

---

### Authentication

#### POST /auth/login
User login.

**Request Body:**
```json
{
  "username": "user",
  "password": "password"
}
```

**Response:**
```json
{
  "success": true,
  "token": "jwt-token",
  "expires_in": 86400,
  "user": {"username": "user", "role": "user"}
}
```

#### POST /auth/register
User registration.

#### POST /auth/logout
User logout.

#### POST /auth/verify
Verify authentication token.

#### POST /auth/refresh
Refresh authentication token.

---

### Contacts

#### GET /contacts
Get all contacts.

#### POST /contacts
Create new contact.

**Request Body:**
```json
{
  "name": "John Doe",
  "info": {"phone": "123-456-7890"}
}
```

#### GET /contacts/<id>
Get specific contact.

#### PUT /contacts/<id>
Update contact.

#### DELETE /contacts/<id>
Delete contact.

---

## Error Responses

All endpoints return errors in this format:

```json
{
  "error": "Error message",
  "timestamp": "2024-01-01T00:00:00",
  "path": "/api/v1/endpoint"
}
```

### HTTP Status Codes

| Code | Description |
|------|-------------|
| 200 | Success |
| 201 | Created |
| 400 | Bad Request |
| 401 | Unauthorized |
| 404 | Not Found |
| 429 | Rate Limit Exceeded |
| 500 | Internal Server Error |

---

## Rate Limits

| Endpoint | Limit |
|----------|-------|
| /chat | 30/minute |
| /voice/* | 10/minute |
| All others | 100/minute |

Rate limit headers:
- `X-RateLimit-Limit`: Maximum requests
- `X-RateLimit-Remaining`: Remaining requests

---

## WebSocket

Connect to WebSocket for real-time communication:

```
ws://localhost:5000/ws
```

### Events

#### Client → Server

- `chat_message`: Send chat message
- `join_room`: Join a room
- `leave_room`: Leave a room
- `voice_message`: Send voice message
- `ping`: Keep-alive ping
- `authenticate`: Authenticate connection

#### Server → Client

- `connected`: Connection established
- `chat_response`: AI response
- `typing_start`: Typing indicator
- `typing_end`: Typing complete
- `room_joined`: Joined room
- `room_left`: Left room
- `broadcast`: Broadcast message
- `pong`: Ping response
- `error`: Error message

---

## SDK Examples

### Python

```python
import requests

# Chat
response = requests.post('http://localhost:5000/api/v1/chat', json={
    'message': 'Hello!'
})
data = response.json()
print(data['response'])

# With authentication
headers = {'Authorization': 'Bearer token'}
response = requests.get('http://localhost:5000/api/v1/conversations', headers=headers)
```

### JavaScript

```javascript
// Chat
const response = await fetch('http://localhost:5000/api/v1/chat', {
    method: 'POST',
    headers: {'Content-Type': 'application/json'},
    body: JSON.stringify({message: 'Hello!'})
});
const data = await response.json();
console.log(data.response);

// WebSocket
const ws = new WebSocket('ws://localhost:5000/ws');
ws.onmessage = (event) => {
    const data = JSON.parse(event.data);
    console.log(data);
};
ws.send(JSON.stringify({type: 'chat_message', message: 'Hello!'}));
```

### cURL

```bash
# Chat
curl -X POST http://localhost:5000/api/v1/chat \
  -H "Content-Type: application/json" \
  -d '{"message": "Hello!"}'

# With auth
curl -X GET http://localhost:5000/api/v1/conversations \
  -H "Authorization: Bearer token"

# Voice TTS
curl -X POST http://localhost:5000/api/v1/voice/speak \
  -H "Content-Type: application/json" \
  -d '{"text": "Hello world"}'