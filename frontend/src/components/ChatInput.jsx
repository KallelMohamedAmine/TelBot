// ChatInput.jsx — textarea + send button + paperclip (upload later)

import { useState,useRef } from 'react'

function ChatInput({ onSend,onUpload, disabled = false }) {
  const [text, setText] = useState('')
  const fileInputRef = useRef(null)
  const [uploading, setUploading] = useState(false)
  function handleSubmit() {
    const question = text.trim()
    if (!question || disabled) return

    onSend(question)   
    setText('')       
  }
  async function handleFileChange(e) {
    const file = e.target.files[0]
    if (!file) return
  
    setUploading(true)
    try {
      await onUpload(file)        
    } finally {
      setUploading(false)
      e.target.value = ''           
    }
  }
  return (
    <div className="relative z-10 px-4 pb-3">
      <div className="mx-auto max-w-[52rem]">
        <div className="flex items-end gap-2 rounded-2xl border border-sky-100 bg-white/85 p-3 shadow-lg shadow-sky-100/50 backdrop-blur-sm">
          {/* Paperclip — triggers hidden file input */}
          <button
            type="button"
            onClick={() => fileInputRef.current?.click()}
            disabled={uploading || disabled}
            className="flex h-9 w-9 shrink-0 items-center justify-center text-slate-500 transition hover:text-sky-600 disabled:opacity-50"
            aria-label="Upload document"
          >
            <svg viewBox="0 0 24 24" className="h-5 w-5" fill="none" aria-hidden="true">
              <path
                d="M21.44 11.05l-9.19 9.19a6 6 0 0 1-8.49-8.49l9.19-9.19a4 4 0 0 1 5.66 5.66L9.41 17.41a2 2 0 0 1-2.83-2.83l8.49-8.48"
                stroke="currentColor"
                strokeWidth="2"
                strokeLinecap="round"
                strokeLinejoin="round"
              />
            </svg>
          </button>

          {/* Controlled input — value lives in React state, not the DOM */}
          <textarea
            value={text}
            onChange={(e) => setText(e.target.value)}
            onKeyDown={(e) => {
              if (e.key === 'Enter' && !e.shiftKey) {
                e.preventDefault()
                handleSubmit()
              }
            }}
            placeholder="Type your query here…"
            disabled={disabled}
            className="min-h-10 flex-1 resize-none bg-transparent px-1 py-2 text-slate-700 outline-none placeholder:text-slate-400 disabled:opacity-50"
            rows={1}
          />

          <button
            type="button"
            onClick={handleSubmit}
            disabled={disabled}
            className="flex h-9 w-9 shrink-0 items-center justify-center rounded-full bg-sky-500 text-white shadow-md transition hover:bg-sky-600 disabled:opacity-50"
            aria-label="Send message"
          >
            <svg viewBox="0 0 24 24" className="h-4 w-4" fill="none" aria-hidden="true">
              <path
                d="M5 12h14M13 6l6 6-6 6"
                stroke="currentColor"
                strokeWidth="2.2"
                strokeLinecap="round"
                strokeLinejoin="round"
              />
            </svg>
          </button>
        </div>

        <p className="mt-2 text-center text-xs text-slate-400">
          TelBot is an AI assistant and can make mistakes. Please double-check responses.
        </p>
        {/* Hidden file input — triggered by the paperclip button above */}
        <input
          ref={fileInputRef}
          type="file"
          accept=".pdf,.docx,.txt,.md,.pptx,.xlsx"
          className="hidden"
          onChange={handleFileChange}
        />
      </div>
    </div>
  )
}

export default ChatInput