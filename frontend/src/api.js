const API_URL = import.meta.env.VITE_API_URL || 'http://localhost:8000'

export async function streamChat(question, history, sessionId,onToken, onSources, onError) {
  const response = await fetch(`${API_URL}/chat/stream`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({
      question,
      top_k: 5,
      history, 
      session_id : sessionId, 
    }),
  })

  if (!response.ok) {
    onError(`Server error ${response.status}`)
    return
  }
  if (!response.body) {
    onError('Streaming response has no body')
    return
  }

  const reader = response.body.getReader()
  const decoder = new TextDecoder()
  let buffer = ''

  while (true) {
    const { value, done } = await reader.read()
    if (done) break
    buffer += decoder.decode(value, { stream: true })
    const lines = buffer.split('\n')
    buffer = lines.pop()
    for (const line of lines) {
      if (!line.trim()) continue
      const msg = JSON.parse(line)
      if (msg.type === 'token') onToken(msg.content)
      // sources line now also carries mode ('grounded' or 'general')
      else if (msg.type === 'sources') onSources(msg.sources, msg.mode)
      else if (msg.type === 'error') onError(msg.detail)
    }
  }
}

export async function uploadDocument(file){
  
  const body = new FormData()
  body.append('file', file)
  const response = await fetch(`${API_URL}/documents`,{
    method:'POST',
    body,
  })
  const data = await response.json()
  if (!response.ok){
    throw new Error(data.detail || `upload failed (${response.status})`)

  }
  return data


}
export async function listSessions() {
  const response = await fetch(`${API_URL}/sessions`)
  if (!response.ok) {
    throw new Error(`Failed to list sessions (${response.status})`)
  }
  return response.json()
 
}

export async function createSession() {
  const response = await fetch(`${API_URL}/sessions`, { method: 'POST' })
  if (!response.ok) {
    throw new Error(`Failed to create session (${response.status})`)
  }
  return response.json()
}


export async function getSession(sessionId) {
  const response = await fetch(`${API_URL}/sessions/${sessionId}`)
  if (!response.ok) {
    throw new Error(`Failed to load session (${response.status})`)
  }
  return response.json()
}

export async function deleteSession(sessionId) {
  const response = await fetch(`${API_URL}/sessions/${sessionId}`, {
    method: 'DELETE',
  })
  if (!response.ok) {
    throw new Error(`Failed to delete session (${response.status})`)
  }
  return response.json()
}

export async function deleteAllSessions() {
  const response = await fetch(`${API_URL}/sessions`, {
    method: 'DELETE',
  })
  if (!response.ok) {
    throw new Error(`Failed to clear sessions (${response.status})`)
  }
  return response.json()
}

export async function setSessionPinned(sessionId, pinned) {
  const response = await fetch(`${API_URL}/sessions/${sessionId}`, {
    method: 'PATCH',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ pinned }),
  })
  if (!response.ok) {
    throw new Error(`Failed to update session (${response.status})`)
  }
  return response.json()
}

export async function getHealth() {
  const response = await fetch(`${API_URL}/health`)
  if (!response.ok) {
    throw new Error(`Health check failed (${response.status})`)
  }
  return response.json()
}













