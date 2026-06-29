

import { useEffect, useRef } from 'react'
import Message from './Message.jsx'

function MessageList({ messages }) {
  
  const bottomRef = useRef(null)


  useEffect(() => {
    bottomRef.current?.scrollIntoView({ behavior: 'smooth' })
  }, [messages])  

  if (messages.length === 0) {
    return (
      <p className="text-center text-slate-400">
        Ask a question about your documents…
      </p>
    )
  }

  return (
    <div className="mx-auto max-w-[52rem] space-y-6">
      {messages.map((message) => (
        <Message key={message.id} message={message} />
      ))}
      <div ref={bottomRef} />
    </div>
  )
}

export default MessageList