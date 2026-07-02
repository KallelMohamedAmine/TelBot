const API_URL = import.meta.env.VITE_API_URL || "http://localhost:8000"
/**
@param {string} question
@param {function(string):void} onToken
@param {function(string):void} onSources
@param {function(string):void} onError
*/

export async function streamChat(question , onToken , onSources,onError){
    const response = await fetch(`${API_URL}/chat/stream`,{
        method: "POST",
        headers:{'Content-Type': 'application/json' },
    body: JSON.stringify({ question, top_k: 5 }),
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
    // Split on newlines — each line is one JSON object (NDJSON)
    const lines = buffer.split('\n')
    buffer = lines.pop() // keep incomplete last line for next chunk
    for (const line of lines) {
      if (!line.trim()) continue
      const msg = JSON.parse(line)
      if (msg.type === 'token') onToken(msg.content)
      else if (msg.type === 'sources') onSources(msg.sources)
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