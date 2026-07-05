
import { useState } from 'react'
import MessageList from './components/MessageList.jsx'
import ChatInput from './components/ChatInput.jsx'
import { streamChat ,uploadDocument} from './api.js'
function App() {
  const [messages, setMessages] = useState([])
  const [isStreaming, setIsStreaming] = useState(false)

  async function handleSend(question) {
    const userId = Date.now()
    const botId = userId + 1

    // Build history from the last 6 user+bot messages (skip system messages)
    const history = messages
      .filter((m) => m.role === 'user' || m.role === 'bot')
      .slice(-6)
      .map((m) => ({ role: m.role, text: m.text }))

    setMessages((prev) => [
      ...prev,
      { id: userId, role: 'user', text: question },
      { id: botId, role: 'bot', text: '', sources: [], mode: 'grounded' },
    ])
    setIsStreaming(true)
  
    try {
      await streamChat(
        question,
        history,        
  
        (token) => {
          setMessages((prev) =>
            prev.map((m) =>
              m.id === botId ? { ...m, text: m.text + token } : m
            )
          )
        },
  
       
        (sources, mode) => {
          setMessages((prev) =>
            prev.map((m) =>
              m.id === botId ? { ...m, sources, mode } : m
            )
          )
        },
  
        (detail) => {
          setMessages((prev) =>
            prev.map((m) =>
              m.id === botId ? { ...m, text: `Error: ${detail}` } : m
            )
          )
        }
      )
    } catch (err) {
      setMessages((prev) =>
        prev.map((m) =>
          m.id === botId ? { ...m, text: `Error: ${err.message}` } : m
        )
      )
    } finally {
      setIsStreaming(false)
    }
  }
  async function handleUpload(file) {
    // Show "uploading…" immediately in the chat as a system message
    const statusId = Date.now()
    setMessages((prev) => [
      ...prev,
      {
        id: statusId,
        role: 'system',
        text: `Uploading ${file.name}…`,
      },
    ])
  
    try {
      const result = await uploadDocument(file)
  
      const text =
        result.status === 'already_exists'
          ? `"${result.existing_filename}" is already in the knowledge base (${result.chunks_count} chunks).`
          : `"${result.filename}" ingested successfully — ${result.chunks_count} chunks added. You can now ask questions about it.`
  
      // Replace the "uploading…" message with the result
      setMessages((prev) =>
        prev.map((m) => (m.id === statusId ? { ...m, text, success: true } : m))
      )
    } catch (err) {
      setMessages((prev) =>
        prev.map((m) =>
          m.id === statusId ? { ...m, text: `Upload failed: ${err.message}`, error: true } : m
        )
      )
    }
  }

  return (
    // h-screen = full viewport height, flex = side-by-side columns
    <div className="flex h-screen overflow-hidden">

      {/* ── LEFT: Sidebar ── */}
      <aside className="flex w-64 shrink-0 flex-col border-r border-sky-100 bg-white/80 p-4 backdrop-blur-sm">
        {/* shrink-0 = sidebar keeps its width; won't squash when chat grows */}

        <button
          type="button"
          className="mb-6 flex w-full items-center gap-2 rounded-lg px-3 py-2.5 text-sm font-medium text-slate-700 transition hover:bg-sky-50"
        >
          <svg viewBox="0 0 24 24" className="h-4 w-4 shrink-0" fill="none" aria-hidden="true">
            <path
              d="M12 20h9M16.5 3.5a2.12 2.12 0 0 1 3 3L7 19l-4 1 1-4L16.5 3.5Z"
              stroke="currentColor"
              strokeWidth="2"
              strokeLinecap="round"
              strokeLinejoin="round"
            />
          </svg>
          New Chat
        </button>

        <p className="mb-2 text-xs font-semibold uppercase tracking-wide text-slate-400">
          Chats History
        </p>

        {/* Placeholder list — real history comes later (stretch goal) */}
        <ul className="flex-1 space-y-1 text-sm text-slate-500">
          <li className="cursor-pointer rounded-lg px-3 py-2 hover:bg-sky-50">
            Random Chat 1
          </li>
          <li className="cursor-pointer rounded-lg px-3 py-2 hover:bg-sky-50">
            Random Chat 2
          </li>
        </ul>

        {/* Bottom nav — visual only for now */}
        <nav className="space-y-1 border-t border-sky-100 pt-4 text-sm text-slate-500">
          <p className="flex cursor-pointer items-center gap-2 rounded-lg px-3 py-2 hover:bg-sky-50">
            <svg viewBox="0 0 24 24" className="h-4 w-4 shrink-0" fill="none" aria-hidden="true">
              <circle cx="12" cy="12" r="9" stroke="currentColor" strokeWidth="1.8" />
              <path d="M12 8v4M12 16h.01" stroke="currentColor" strokeWidth="1.8" strokeLinecap="round" />
            </svg>
            Help
          </p>
          <p className="flex cursor-pointer items-center gap-2 rounded-lg px-3 py-2 hover:bg-sky-50">
            <svg viewBox="0 0 24 24" className="h-4 w-4 shrink-0" fill="none" aria-hidden="true">
              <path d="M12 8v4l3 3" stroke="currentColor" strokeWidth="1.8" strokeLinecap="round" strokeLinejoin="round" />
              <circle cx="12" cy="12" r="9" stroke="currentColor" strokeWidth="1.8" />
            </svg>
            Activity
          </p>
          <p className="flex cursor-pointer items-center gap-2 rounded-lg px-3 py-2 hover:bg-sky-50">
            <svg viewBox="0 0 24 24" className="h-4 w-4 shrink-0" fill="none" aria-hidden="true">
              <path d="M12 15a3 3 0 1 0 0-6 3 3 0 0 0 0 6Z" stroke="currentColor" strokeWidth="1.8" />
              <path d="M19.4 15a1.65 1.65 0 0 0 .33 1.82l.06.06a2 2 0 0 1-2.83 2.83l-.06-.06a1.65 1.65 0 0 0-1.82-.33 1.65 1.65 0 0 0-1 1.51V21a2 2 0 0 1-4 0v-.09A1.65 1.65 0 0 0 9 19.4a1.65 1.65 0 0 0-1.82.33l-.06.06a2 2 0 0 1-2.83-2.83l.06-.06A1.65 1.65 0 0 0 4.68 15a1.65 1.65 0 0 0-1.51-1H3a2 2 0 0 1 0-4h.09A1.65 1.65 0 0 0 4.6 9a1.65 1.65 0 0 0-.33-1.82l-.06-.06a2 2 0 0 1 2.83-2.83l.06.06A1.65 1.65 0 0 0 9 4.68a1.65 1.65 0 0 0 1-1.51V3a2 2 0 0 1 4 0v.09a1.65 1.65 0 0 0 1 1.51 1.65 1.65 0 0 0 1.82-.33l.06-.06a2 2 0 0 1 2.83 2.83l-.06.06A1.65 1.65 0 0 0 19.4 9a1.65 1.65 0 0 0 1.51 1H21a2 2 0 0 1 0 4h-.09a1.65 1.65 0 0 0-1.51 1Z" stroke="currentColor" strokeWidth="1.8" />
            </svg>
            Settings
          </p>
        </nav>
      </aside>

      {/* ── RIGHT: Main chat column ── */}
      <main className="relative flex flex-1 flex-col">
        {/* flex-1 = take all remaining horizontal space */}

      {/* Decorative background: blue/purple wash + visible soft texture */}
    <div className="pointer-events-none absolute inset-0 overflow-hidden bg-sky-50">
      {/* Wide color wash, closer to the reference image */}
      <div className="absolute inset-0 bg-[radial-gradient(circle_at_35%_45%,rgba(56,189,248,0.70)_0%,rgba(56,189,248,0.38)_30%,transparent_60%),radial-gradient(circle_at_72%_30%,rgba(217,70,239,0.45)_0%,rgba(217,70,239,0.20)_25%,transparent_52%),radial-gradient(circle_at_12%_92%,rgba(168,85,247,0.35)_0%,transparent_38%)]" />
      {/* Fine dotted grain. This creates the "texture" feeling without using an image. */}
      <div className="absolute inset-0 opacity-45 [background-image:radial-gradient(circle,rgba(37,99,235,0.22)_0.7px,transparent_0.8px)] [background-size:4px_4px]" />

      {/* Light white veil so the texture stays clean, not dirty */}
      <div className="absolute inset-0 bg-white/25" />
    </div>
        {/* Header */}
        <header className="relative z-10 border-b border-white/50 px-6 py-4">
          <h1 className="text-xl font-semibold text-slate-800">TelBot</h1>
          <p className="text-sm text-slate-500">Ask questions about your documents</p>
        </header>

        {/* Messages area — MessageList component goes here next step */}
        <div className="relative z-10 flex-1 overflow-y-auto p-6">
          <MessageList messages={messages} />
        </div>

        {/* Input — now lives in ChatInput.jsx */}
        <ChatInput onSend={handleSend} onUpload={handleUpload} disabled={isStreaming}   />
      </main>
    </div>
  )
}

export default App