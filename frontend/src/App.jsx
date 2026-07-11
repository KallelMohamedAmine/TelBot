import { useState, useEffect } from 'react'
import MessageList from './components/MessageList.jsx'
import ChatInput from './components/ChatInput.jsx'
import {
  streamChat,
  uploadDocument,
  listSessions,
  createSession,
  getSession,
  deleteSession,
  deleteAllSessions,
  setSessionPinned,
  getHealth,
} from './api.js'

function App() {
  const [messages, setMessages] = useState([])
  const [isStreaming, setIsStreaming] = useState(false)
  const [sessions, setSessions] = useState([])
  const [activeSessionId, setActiveSessionId] = useState(null)
  const [menuSessionId, setMenuSessionId] = useState(null)
  const [showHelp, setShowHelp] = useState(false)
  const [showStatus, setShowStatus] = useState(false)
  const [showSettings, setShowSettings] = useState(false)
  const [confirmClear, setConfirmClear] = useState(false)
  const [health, setHealth] = useState(null)
  const [healthError, setHealthError] = useState(null)
  const [healthLoading, setHealthLoading] = useState(false)

  async function refreshSessions() {
    const list = await listSessions()
    setSessions(list)
    return list
  }

  useEffect(() => {
    async function boot() {
      try {
        // Empty draft is local only — no DB row / no sidebar entry until first prompt
        setActiveSessionId(null)
        setMessages([])
        await refreshSessions()
      } catch (err) {
        console.error('Failed to load sessions:', err)
      }
    }
    boot()
  }, [])

  // Close the ⋮ menu / help / status / settings bubble when clicking anywhere else
  useEffect(() => {
    if (!menuSessionId && !showHelp && !showStatus && !showSettings) return
    function onDocClick() {
      setMenuSessionId(null)
      setShowHelp(false)
      setShowStatus(false)
      setShowSettings(false)
      setConfirmClear(false)
    }
    document.addEventListener('click', onDocClick)
    return () => document.removeEventListener('click', onDocClick)
  }, [menuSessionId, showHelp, showStatus, showSettings])

  async function openStatusPanel(e) {
    e.stopPropagation()
    setMenuSessionId(null)
    setShowHelp(false)
    setShowSettings(false)
    setConfirmClear(false)
    const opening = !showStatus
    setShowStatus(opening)
    if (!opening) return
    setHealthLoading(true)
    setHealthError(null)
    try {
      const data = await getHealth()
      // Panel is open → UI is up; keep frontend green in Status even if the
      // backend's FRONTEND_URL probe fails (e.g. local Vite vs Docker network).
      setHealth({
        ...data,
        checks: { ...(data.checks || {}), frontend: 'ok' },
      })
    } catch (err) {
      setHealth({
        status: 'degraded',
        checks: { frontend: 'ok', backend: 'unreachable' },
        models: {},
      })
      setHealthError(null)
    } finally {
      setHealthLoading(false)
    }
  }

  async function handleClearAllSessions() {
    try {
      await deleteAllSessions()
      setActiveSessionId(null)
      setMessages([])
      setSessions([])
      setConfirmClear(false)
      setShowSettings(false)
    } catch (err) {
      console.error('Failed to clear sessions:', err)
    }
  }

  async function handleNewChat() {
    if (isStreaming) return
    // Already on a blank draft — nothing to do
    const hasUserOrBot = messages.some((m) => m.role === 'user' || m.role === 'bot')
    if (!hasUserOrBot && activeSessionId === null) {
      return
    }
    // Local empty draft only — appears in sidebar after first send
    setActiveSessionId(null)
    setMessages([])
  }

  async function handleSelectSession(sessionId) {
    if (isStreaming || sessionId === activeSessionId) return
    setMenuSessionId(null)
    try {
      const detail = await getSession(sessionId)
      setActiveSessionId(detail.id)
      setMessages(
        detail.messages.map((m) => ({
          id: m.id,
          role: m.role,
          text: m.text,
          sources: m.sources || [],
          mode: m.mode || 'grounded',
        }))
      )
    } catch (err) {
      console.error('Failed to open chat:', err)
    }
  }

  async function handleDeleteSession(sessionId) {
    setMenuSessionId(null)
    try {
      await deleteSession(sessionId)
      if (activeSessionId === sessionId) {
        setActiveSessionId(null)
        setMessages([])
      }
      await refreshSessions()
    } catch (err) {
      console.error('Failed to delete chat:', err)
    }
  }

  async function handleTogglePin(sessionId, currentlyPinned) {
    setMenuSessionId(null)
    try {
      await setSessionPinned(sessionId, !currentlyPinned)
      await refreshSessions()
    } catch (err) {
      console.error('Failed to pin chat:', err)
    }
  }

  async function handleSend(question) {
    let sessionId = activeSessionId
    if (!sessionId) {
      // Register in DB only when the user actually sends a prompt
      const created = await createSession()
      sessionId = created.id
      setActiveSessionId(sessionId)
      // Do NOT refreshSessions here — empty sessions are hidden/deleted from the list
    }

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
        sessionId,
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
      // Title is set on the backend after the first message — refresh sidebar
      await refreshSessions()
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
          ? `"${result.existing_filename}" is already in the knowledge base.`
          : `"${result.filename}" uploaded successfully. You can now ask questions about it.`

      setMessages((prev) =>
        prev.map((m) => (m.id === statusId ? { ...m, text, success: true } : m))
      )
    } catch (err) {
      setMessages((prev) =>
        prev.map((m) =>
          m.id === statusId
            ? { ...m, text: `Upload failed: ${err.message}`, error: true }
            : m
        )
      )
    }
  }

  return (
    <div className="flex h-screen overflow-hidden">
      {/* ── LEFT: Sidebar ── */}
      <aside className="flex w-64 shrink-0 flex-col border-r border-sky-100 bg-white/80 p-4 backdrop-blur-sm">
        <button
          type="button"
          onClick={handleNewChat}
          disabled={isStreaming}
          className="mb-6 flex w-full items-center gap-2 rounded-lg px-3 py-2.5 text-sm font-medium text-slate-700 transition hover:bg-sky-50 disabled:opacity-50"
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

        <ul className="flex-1 space-y-1 overflow-y-auto text-sm text-slate-500">
          {sessions.length === 0 && (
            <li className="px-3 py-2 text-slate-400">No chats yet</li>
          )}
          {sessions.map((s) => (
            <li key={s.id} className="group relative">
              <div
                className={`flex items-center gap-1 rounded-lg transition hover:bg-sky-50 ${
                  s.id === activeSessionId ? 'bg-sky-50' : ''
                }`}
              >
                <button
                  type="button"
                  onClick={() => handleSelectSession(s.id)}
                  disabled={isStreaming}
                  className={`flex min-w-0 flex-1 items-center gap-1.5 truncate px-3 py-2 text-left disabled:opacity-50 ${
                    s.id === activeSessionId
                      ? 'font-medium text-slate-800'
                      : ''
                  }`}
                >
                  {s.pinned ? (
                    <svg
                      viewBox="0 0 24 24"
                      className="h-3.5 w-3.5 shrink-0 text-sky-500"
                      fill="currentColor"
                      aria-hidden="true"
                    >
                      <path d="M16 12V4h1V2H7v2h1v8l-2 2v2h5.2v6h1.6v-6H18v-2l-2-2z" />
                    </svg>
                  ) : null}
                  <span className="truncate">{s.title || 'New chat'}</span>
                </button>

                <button
                  type="button"
                  aria-label="Chat options"
                  disabled={isStreaming}
                  onClick={(e) => {
                    e.stopPropagation()
                    setMenuSessionId((prev) => (prev === s.id ? null : s.id))
                  }}
                  className={`mr-1 flex h-7 w-7 shrink-0 items-center justify-center rounded-md text-slate-400 opacity-0 transition hover:bg-sky-100 hover:text-slate-700 group-hover:opacity-100 disabled:opacity-50 ${
                    menuSessionId === s.id ? 'opacity-100' : ''
                  }`}
                >
                  <svg viewBox="0 0 24 24" className="h-4 w-4" fill="currentColor" aria-hidden="true">
                    <circle cx="12" cy="5" r="1.6" />
                    <circle cx="12" cy="12" r="1.6" />
                    <circle cx="12" cy="19" r="1.6" />
                  </svg>
                </button>
              </div>

              {menuSessionId === s.id && (
                <div
                  className="absolute right-1 top-9 z-20 w-36 overflow-hidden rounded-lg border border-sky-100 bg-white py-1 shadow-lg shadow-sky-100/60"
                  onClick={(e) => e.stopPropagation()}
                >
                  <button
                    type="button"
                    className="block w-full px-3 py-2 text-left text-sm text-slate-700 hover:bg-sky-50"
                    onClick={() => handleTogglePin(s.id, Boolean(s.pinned))}
                  >
                    {s.pinned ? 'Unpin' : 'Pin'}
                  </button>
                  <button
                    type="button"
                    className="block w-full px-3 py-2 text-left text-sm text-red-600 hover:bg-red-50"
                    onClick={() => handleDeleteSession(s.id)}
                  >
                    Delete
                  </button>
                </div>
              )}
            </li>
          ))}
        </ul>

        <nav className="relative space-y-1 border-t border-sky-100 pt-4 text-sm text-slate-500">
          <div className="relative">
            <button
              type="button"
              onClick={(e) => {
                e.stopPropagation()
                setMenuSessionId(null)
                setShowStatus(false)
                setShowSettings(false)
                setConfirmClear(false)
                setShowHelp((open) => !open)
              }}
              className="flex w-full cursor-pointer items-center gap-2 rounded-lg px-3 py-2 text-left hover:bg-sky-50"
            >
              <svg viewBox="0 0 24 24" className="h-4 w-4 shrink-0" fill="none" aria-hidden="true">
                <circle cx="12" cy="12" r="9" stroke="currentColor" strokeWidth="1.8" />
                <path
                  d="M12 8v4M12 16h.01"
                  stroke="currentColor"
                  strokeWidth="1.8"
                  strokeLinecap="round"
                />
              </svg>
              Help
            </button>

            {showHelp && (
              <div
                className="absolute bottom-full left-0 z-30 mb-2 w-56 rounded-xl border border-sky-100 bg-white p-3 shadow-lg shadow-sky-100/60"
                onClick={(e) => e.stopPropagation()}
              >
                <p className="mb-2 text-xs font-medium text-slate-700">Need help?</p>
                <p className="mb-3 text-xs leading-relaxed text-slate-500">
                  Contact the Telnet team for support or questions about TelBot.
                </p>
                <a
                  href="https://groupe-telnet.com/fr/contact-us/"
                  target="_blank"
                  rel="noopener noreferrer"
                  className="inline-flex items-center gap-1 text-xs font-medium text-sky-600 hover:text-sky-700 hover:underline"
                >
                  Open Telnet contact page
                  <svg viewBox="0 0 24 24" className="h-3 w-3" fill="none" aria-hidden="true">
                    <path
                      d="M7 17L17 7M17 7H9M17 7v8"
                      stroke="currentColor"
                      strokeWidth="2"
                      strokeLinecap="round"
                      strokeLinejoin="round"
                    />
                  </svg>
                </a>
              </div>
            )}
          </div>

          <div className="relative">
            <button
              type="button"
              onClick={openStatusPanel}
              className="flex w-full cursor-pointer items-center gap-2 rounded-lg px-3 py-2 text-left hover:bg-sky-50"
            >
              <svg viewBox="0 0 24 24" className="h-4 w-4 shrink-0" fill="none" aria-hidden="true">
                <path
                  d="M12 8v4l3 3"
                  stroke="currentColor"
                  strokeWidth="1.8"
                  strokeLinecap="round"
                  strokeLinejoin="round"
                />
                <circle cx="12" cy="12" r="9" stroke="currentColor" strokeWidth="1.8" />
              </svg>
              Status
            </button>

            {showStatus && (
              <div
                className="absolute bottom-full left-0 z-30 mb-2 w-60 rounded-xl border border-sky-100 bg-white p-3 shadow-lg shadow-sky-100/60"
                onClick={(e) => e.stopPropagation()}
              >
                <p className="mb-2 text-xs font-medium text-slate-700">System status</p>
                {healthLoading && (
                  <p className="text-xs text-slate-400">Checking…</p>
                )}
                {healthError && (
                  <p className="text-xs text-red-600">{healthError}</p>
                )}
                {!healthLoading && health && (
                  <div className="space-y-2 text-xs text-slate-600">
                    <p>
                      Overall:{' '}
                      <span
                        className={
                          health.status === 'ok'
                            ? 'font-medium text-emerald-600'
                            : 'font-medium text-amber-600'
                        }
                      >
                        {health.status}
                      </span>
                    </p>
                    <ul className="space-y-1">
                      {Object.entries(health.checks || {}).map(([name, value]) => (
                        <li key={name} className="flex justify-between gap-2">
                          <span className="capitalize text-slate-500">{name}</span>
                          <span
                            className={
                              value === 'ok'
                                ? 'font-medium text-emerald-600'
                                : 'font-medium text-red-600'
                            }
                          >
                            {value}
                          </span>
                        </li>
                      ))}
                    </ul>
                    <div className="border-t border-sky-50 pt-2">
                      <p className="text-slate-500">Chat model</p>
                      <p className="font-medium text-slate-700">
                        {health.models?.chat || '—'}
                      </p>
                      <p className="mt-1.5 text-slate-500">Embed model</p>
                      <p className="font-medium text-slate-700">
                        {health.models?.embed || '—'}
                      </p>
                    </div>
                  </div>
                )}
              </div>
            )}
          </div>
          <div className="relative">
            <button
              type="button"
              onClick={(e) => {
                e.stopPropagation()
                setMenuSessionId(null)
                setShowHelp(false)
                setShowStatus(false)
                setConfirmClear(false)
                setShowSettings((open) => !open)
              }}
              className="flex w-full cursor-pointer items-center gap-2 rounded-lg px-3 py-2 text-left hover:bg-sky-50"
            >
              <svg viewBox="0 0 24 24" className="h-4 w-4 shrink-0" fill="none" aria-hidden="true">
                <path
                  d="M12 15a3 3 0 1 0 0-6 3 3 0 0 0 0 6Z"
                  stroke="currentColor"
                  strokeWidth="1.8"
                />
                <path
                  d="M19.4 15a1.65 1.65 0 0 0 .33 1.82l.06.06a2 2 0 0 1-2.83 2.83l-.06-.06a1.65 1.65 0 0 0-1.82-.33 1.65 1.65 0 0 0-1 1.51V21a2 2 0 0 1-4 0v-.09A1.65 1.65 0 0 0 9 19.4a1.65 1.65 0 0 0-1.82.33l-.06.06a2 2 0 0 1-2.83-2.83l.06-.06A1.65 1.65 0 0 0 4.68 15a1.65 1.65 0 0 0-1.51-1H3a2 2 0 0 1 0-4h.09A1.65 1.65 0 0 0 4.6 9a1.65 1.65 0 0 0-.33-1.82l-.06-.06a2 2 0 0 1 2.83-2.83l.06.06A1.65 1.65 0 0 0 9 4.68a1.65 1.65 0 0 0 1-1.51V3a2 2 0 0 1 4 0v.09a1.65 1.65 0 0 0 1 1.51 1.65 1.65 0 0 0 1.82-.33l.06-.06a2 2 0 0 1 2.83 2.83l-.06.06A1.65 1.65 0 0 0 19.4 9a1.65 1.65 0 0 0 1.51 1H21a2 2 0 0 1 0 4h-.09a1.65 1.65 0 0 0-1.51 1Z"
                  stroke="currentColor"
                  strokeWidth="1.8"
                />
              </svg>
              Settings
            </button>

            {showSettings && (
              <div
                className="absolute bottom-full left-0 z-30 mb-2 w-60 rounded-xl border border-sky-100 bg-white p-3 shadow-lg shadow-sky-100/60"
                onClick={(e) => e.stopPropagation()}
              >
                <p className="mb-2 text-xs font-medium text-slate-700">Settings</p>

                {!confirmClear ? (
                  <button
                    type="button"
                    className="mb-2 block w-full rounded-lg px-2 py-2 text-left text-xs text-red-600 hover:bg-red-50"
                    onClick={() => setConfirmClear(true)}
                  >
                    Delete all chat sessions
                  </button>
                ) : (
                  <div className="mb-2 rounded-lg bg-red-50 p-2">
                    <p className="mb-2 text-xs text-red-700">
                      Delete every chat permanently? This cannot be undone.
                    </p>
                    <div className="flex gap-2">
                      <button
                        type="button"
                        className="rounded-md bg-red-600 px-2 py-1 text-xs font-medium text-white hover:bg-red-700"
                        onClick={handleClearAllSessions}
                      >
                        Confirm
                      </button>
                      <button
                        type="button"
                        className="rounded-md px-2 py-1 text-xs text-slate-600 hover:bg-white"
                        onClick={() => setConfirmClear(false)}
                      >
                        Cancel
                      </button>
                    </div>
                  </div>
                )}

                <a
                  href="https://groupe-telnet.com/fr/"
                  target="_blank"
                  rel="noopener noreferrer"
                  className="inline-flex items-center gap-1 text-xs font-medium text-sky-600 hover:text-sky-700 hover:underline"
                >
                  About Telnet
                  <svg viewBox="0 0 24 24" className="h-3 w-3" fill="none" aria-hidden="true">
                    <path
                      d="M7 17L17 7M17 7H9M17 7v8"
                      stroke="currentColor"
                      strokeWidth="2"
                      strokeLinecap="round"
                      strokeLinejoin="round"
                    />
                  </svg>
                </a>
              </div>
            )}
          </div>
        </nav>
      </aside>

      {/* ── RIGHT: Main chat column ── */}
      <main className="relative flex flex-1 flex-col">
        <div className="pointer-events-none absolute inset-0 overflow-hidden bg-sky-50">
          <div className="absolute inset-0 bg-[radial-gradient(circle_at_35%_45%,rgba(56,189,248,0.70)_0%,rgba(56,189,248,0.38)_30%,transparent_60%),radial-gradient(circle_at_72%_30%,rgba(217,70,239,0.45)_0%,rgba(217,70,239,0.20)_25%,transparent_52%),radial-gradient(circle_at_12%_92%,rgba(168,85,247,0.35)_0%,transparent_38%)]" />
          <div className="absolute inset-0 opacity-45 [background-image:radial-gradient(circle,rgba(37,99,235,0.22)_0.7px,transparent_0.8px)] [background-size:4px_4px]" />
          <div className="absolute inset-0 bg-white/25" />
        </div>

        <header className="relative z-10 border-b border-white/50 px-6 py-4">
          <h1 className="text-xl font-semibold text-slate-800">TelBot</h1>
          <p className="text-sm text-slate-500">Ask questions about your documents</p>
        </header>

        <div className="relative z-10 flex-1 overflow-y-auto p-6">
          <MessageList messages={messages} />
        </div>

        <ChatInput onSend={handleSend} onUpload={handleUpload} disabled={isStreaming} />
      </main>
    </div>
  )
}

export default App
