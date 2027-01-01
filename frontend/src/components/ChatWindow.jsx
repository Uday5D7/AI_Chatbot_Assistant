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
  const [model, setModel] = useState('gemini-helium')
  const bottomRef = useRef(null)
  const pendingTextRef = useRef('')
  const rafRef = useRef(null)

  useEffect(() => {
    setMessages(initialMessages || [])
  }, [chatId, initialMessages])

  useEffect(() => {
    bottomRef.current?.scrollIntoView({ behavior: streaming ? 'auto' : 'smooth' })
  }, [messages, streaming])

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

      if (!res.ok) {
        let detail = `Request failed (${res.status})`
        try {
          const errJson = await res.json()
          if (errJson?.detail) detail = errJson.detail
        } catch {
          // ignore non-JSON error body
        }
        throw new Error(detail)
      }

      const reader = res.body.getReader()
      const decoder = new TextDecoder()
      let buffer = ''

      const flushPending = () => {
        rafRef.current = null
        const chunkToAppend = pendingTextRef.current
        if (!chunkToAppend) return
        pendingTextRef.current = ''
        setMessages((prev) => {
          const copy = [...prev]
          const last = copy[copy.length - 1]
          if (last?.role === 'assistant') {
            copy[copy.length - 1] = { ...last, content: last.content + chunkToAppend }
          }
          return copy
        })
      }

      while (true) {
        const { value, done } = await reader.read()
        if (done) break
        buffer += decoder.decode(value, { stream: true })

        const parts = buffer.split('\n\n')
        buffer = parts.pop()

        for (const part of parts) {
          if (part.startsWith('event: done')) continue
          const raw = part.replace(/^data: ?/, '')
          if (!raw || raw === '[DONE]') continue
          let text = raw
          try {
            const parsed = JSON.parse(raw)
            if (typeof parsed?.text === 'string') text = parsed.text
          } catch {
            // fallback for plain-text SSE payloads
          }
          if (!text) continue
          pendingTextRef.current += text
          if (rafRef.current === null) {
            rafRef.current = requestAnimationFrame(flushPending)
          }
        }
      }

      if (rafRef.current !== null) {
        cancelAnimationFrame(rafRef.current)
      }
      flushPending()
    } catch (err) {
      setMessages((prev) => {
        const copy = [...prev]
        copy[copy.length - 1] = {
          ...copy[copy.length - 1],
          content: err?.message || 'Something went wrong reaching the server.',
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
