/**
 * Chat input box: auto-growing textarea, send-on-Enter (Shift+Enter
 * for newline), and a model selector.
 */
import { useRef } from 'react'
import { FiSend } from 'react-icons/fi'

const MODELS = ['gemini-helium', 'gemini-4-neon', 'gemini-4-carbon', 'gemini-3.5-flash-lite']

export default function InputBox({ value, onChange, onSend, disabled, model, setModel }) {
  const textareaRef = useRef(null)

  function handleKeyDown(e) {
    if (e.key === 'Enter' && !e.shiftKey) {
      e.preventDefault()
      if (value.trim() && !disabled) onSend()
    }
  }

  function handleInput(e) {
    onChange(e.target.value)
    const ta = textareaRef.current
    if (ta) {
      ta.style.height = 'auto'
      ta.style.height = Math.min(ta.scrollHeight, 200) + 'px'
    }
  }

  return (
    <div className="border-t border-neutral-200 bg-white/80 p-4 dark:border-neutral-800 dark:bg-neutral-950/80">
      <div className="mx-auto flex max-w-3xl items-end gap-2 rounded-2xl border border-neutral-200 bg-white p-2 shadow-sm dark:border-neutral-800 dark:bg-neutral-900">
        <select
          value={model}
          onChange={(e) => setModel(e.target.value)}
          className="shrink-0 rounded-lg bg-transparent px-2 py-2 text-xs text-neutral-500 outline-none"
        >
          {MODELS.map((m) => (
            <option key={m} value={m}>
              {m}
            </option>
          ))}
        </select>

        <textarea
          ref={textareaRef}
          rows={1}
          value={value}
          onChange={handleInput}
          onKeyDown={handleKeyDown}
          placeholder="Message the assistant..."
          className="max-h-[200px] flex-1 resize-none bg-transparent px-2 py-2 text-sm outline-none placeholder:text-neutral-400"
        />

        <button
          onClick={onSend}
          disabled={disabled || !value.trim()}
          className="shrink-0 rounded-xl bg-gradient-to-r from-brand-600 to-brand-500 p-2.5 text-white transition disabled:opacity-40"
        >
          <FiSend size={16} />
        </button>
      </div>
      <p className="mt-2 text-center text-xs text-neutral-400">
        AI can make mistakes. Verify important information.
      </p>
    </div>
  )
}
