
function Message({ message }) {
    const isUser = message.role === 'user'
  
    
    if (isUser) {
      return (
        <div className="flex justify-end">
          <div className="max-w-[75%] rounded-2xl bg-sky-500 px-4 py-2.5 text-white">
            {message.text}
          </div>
        </div>
      )
    }
  
    return (
      <div className="max-w-[85%]">
        
        <p className="whitespace-pre-wrap leading-relaxed text-slate-800">
          {message.text || '…'}
        </p>
  
        {message.sources && message.sources.length > 0 && (
          <div className="mt-3 text-xs text-slate-400">
            <span className="font-medium">Sources: </span>
            {message.sources.map((s, i) => (
              <span key={i}>
                {s.source}
                {i < message.sources.length - 1 ? ', ' : ''}
              </span>
            ))}
          </div>
        )}
      </div>
    )
  }
  
  export default Message