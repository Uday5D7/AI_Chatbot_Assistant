/**
 * Renders a single chat message. Assistant messages are parsed as
 * Markdown (with GFM + fenced code blocks syntax-highlighted via
 * react-syntax-highlighter). Includes a "copy" button per message.
 */
import { memo, useState } from 'react'
import ReactMarkdown from 'react-markdown'
import remarkGfm from 'remark-gfm'
import { Prism as SyntaxHighlighter } from 'react-syntax-highlighter'
import { oneDark } from 'react-syntax-highlighter/dist/esm/styles/prism'
import { FiCopy, FiCheck, FiUser, FiCpu } from 'react-icons/fi'
import { motion } from 'framer-motion'

function MessageBubble({ role, content, isStreaming }) {
  const [copied, setCopied] = useState(false)
  const isUser = role === 'user'

  function handleCopy() {
    navigator.clipboard.writeText(content)
    setCopied(true)
    setTimeout(() => setCopied(false), 1500)
  }

  return (
    <motion.div
      initial={{ opacity: 0, y: 8 }}
      animate={{ opacity: 1, y: 0 }}
      transition={{ duration: 0.2 }}
      className={`flex gap-3 px-4 py-5 ${isUser ? '' : 'bg-neutral-50 dark:bg-neutral-900/40'}`}
    >
      <div
        className={`flex h-8 w-8 shrink-0 items-center justify-center rounded-full ${
          isUser ? 'bg-brand-600' : 'bg-gradient-to-br from-brand-500 to-purple-400'
        } text-white`}
      >
        {isUser ? <FiUser size={16} /> : <FiCpu size={16} />}
      </div>

      <div className="min-w-0 flex-1">
        <div className="prose prose-sm sm:prose-base dark:prose-invert max-w-none prose-pre:bg-transparent prose-pre:p-0">
          <ReactMarkdown
            remarkPlugins={[remarkGfm]}
            components={{
              code({ inline, className, children, ...props }) {
                const match = /language-(\w+)/.exec(className || '')
                return !inline && match ? (
                  <SyntaxHighlighter
                    style={oneDark}
                    language={match[1]}
                    PreTag="div"
                    customStyle={{ borderRadius: '0.5rem', fontSize: '0.85rem' }}
                    {...props}
                  >
                    {String(children).replace(/\n$/, '')}
                  </SyntaxHighlighter>
                ) : (
                  <code className="rounded bg-neutral-200 px-1 py-0.5 dark:bg-neutral-800" {...props}>
                    {children}
                  </code>
                )
              },
            }}
          >
            {content || ''}
          </ReactMarkdown>
          {isStreaming && (
            <span className="ml-1 inline-flex gap-1 align-middle">
              <span className="typing-dot h-1.5 w-1.5 rounded-full bg-neutral-400" />
              <span className="typing-dot h-1.5 w-1.5 rounded-full bg-neutral-400" />
              <span className="typing-dot h-1.5 w-1.5 rounded-full bg-neutral-400" />
            </span>
          )}
        </div>

        {!isUser && content && !isStreaming && (
          <button
            onClick={handleCopy}
            className="mt-2 flex items-center gap-1 text-xs text-neutral-400 hover:text-neutral-600 dark:hover:text-neutral-200"
          >
            {copied ? <FiCheck size={13} /> : <FiCopy size={13} />}
            {copied ? 'Copied' : 'Copy'}
          </button>
        )}
      </div>
    </motion.div>
  )
}

export default memo(MessageBubble)
