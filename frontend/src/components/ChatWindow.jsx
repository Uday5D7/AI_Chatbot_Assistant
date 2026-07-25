/**
 * Renders messages for the active chat and owns the streaming logic:
 * POSTs the new message, then reads the SSE response body chunk-by-chunk,
 * appending text to the in-progress assistant message as it arrives.
 */
import { useEffect, useRef, useState } from 'react'
import MessageBubble from './MessageBubble'
import InputBox from './InputBox'

export default function ChatWindow({ chatId, initialMessages }) {
  const [messages, setMessages] = useState(initialMessages || [])
  const [draft, setDraft] = useState('')
  const [streaming, setStreaming] = useState(false)
  const [model, setModel] = useState('gpt-4o-mini')
  const bottomRef = useRef(null)

  useEffect(() => {
    setMessages(initialMessages || [])
  }, [chatId, initialMessages])

  useEffect(() => {
    bottomRef.current?.scrollIntoView({ behavior: 'smooth' })
  }, [messages])

  async function handleSend() {
    if (!draft.trim() || streaming) return
    const userText = draft
    setDraft('')

    setMessages((prev) => [
      ...prev,
      { id: `local-user-${Date.now()}`, role: 'user', content: userText },
      { id: `local-assistant-${Date.now()}`, role: 'assistant', content: '', streaming: true },
    ])
    setStreaming(true)

    const token = localStorage.getItem('access_token')

    try {
      const res = await fetch(`/api/chats/${chatId}/messages`, {
        method: 'POST',
        headers: {
          'Content-Type': 'application/json',
          Authorization: `Bearer ${token}`,
        },
        body: JSON.stringify({ content: userText, model }),
      })

      const reader = res.body.getReader()
      const decoder = new TextDecoder()
      let buffer = ''

      while (true) {
        const { value, done } = await reader.read()
        if (done) break
        buffer += decoder.decode(value, { stream: true })

        const parts = buffer.split('\n\n')
        buffer = parts.pop()

        for (const part of parts) {
          if (part.startsWith('event: done')) continue
          const text = part.replace(/^data: ?/, '')
          if (!text) continue
          setMessages((prev) => {
            const copy = [...prev]
            const last = copy[copy.length - 1]
            if (last?.role === 'assistant') {
              copy[copy.length - 1] = { ...last, content: last.content + text }
            }
            return copy
          })
        }
      }
    } catch (err) {
      setMessages((prev) => {
        const copy = [...prev]
        copy[copy.length - 1] = {
          ...copy[copy.length - 1],
          content: 'Something went wrong reaching the server.',
        }
        return copy
      })
    } finally {
      setStreaming(false)
      setMessages((prev) => {
        const copy = [...prev]
        const last = copy[copy.length - 1]
        if (last) copy[copy.length - 1] = { ...last, streaming: false }
        return copy
      })
    }
  }

  return (
    <div className="flex h-full flex-1 flex-col">
      <div className="flex-1 overflow-y-auto">
        {messages.length === 0 ? (
          <div className="flex h-full flex-col items-center justify-center text-neutral-400">
            <p className="text-lg font-medium">How can I help you today?</p>
          </div>
        ) : (
          messages.map((m) => (
            <MessageBubble key={m.id} role={m.role} content={m.content} isStreaming={m.streaming} />
          ))
        )}
        <div ref={bottomRef} />
      </div>

      <InputBox
        value={draft}
        onChange={setDraft}
        onSend={handleSend}
        disabled={streaming}
        model={model}
        setModel={setModel}
      />
    </div>
  )
}
