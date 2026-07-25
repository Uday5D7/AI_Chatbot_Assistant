/**
 * Collapsible sidebar: new chat button, search, and the list of chats
 * (pinned first). Supports rename (inline) and delete per chat.
 */
import { useState } from 'react'
import { motion, AnimatePresence } from 'framer-motion'
import { FiPlus, FiSearch, FiTrash2, FiEdit2, FiStar, FiMenu, FiSun, FiMoon, FiLogOut } from 'react-icons/fi'

export default function Sidebar({
  chats,
  activeChatId,
  onSelectChat,
  onNewChat,
  onDeleteChat,
  onRenameChat,
  onTogglePin,
  collapsed,
  setCollapsed,
  darkMode,
  setDarkMode,
  user,
  onLogout,
}) {
  const [query, setQuery] = useState('')
  const [editingId, setEditingId] = useState(null)
  const [editValue, setEditValue] = useState('')

  const filtered = chats.filter((c) => c.title.toLowerCase().includes(query.toLowerCase()))

  function startEdit(chat) {
    setEditingId(chat.id)
    setEditValue(chat.title)
  }

  function commitEdit(chatId) {
    if (editValue.trim()) onRenameChat(chatId, editValue.trim())
    setEditingId(null)
  }

  return (
    <motion.div
      animate={{ width: collapsed ? 64 : 280 }}
      transition={{ duration: 0.2 }}
      className="glass flex h-full flex-col border-r border-neutral-200 bg-white/70 dark:border-neutral-800 dark:bg-neutral-950/70"
    >
      <div className="flex items-center justify-between p-3">
        {!collapsed && (
          <span className="bg-gradient-to-r from-brand-500 to-purple-400 bg-clip-text text-lg font-semibold text-transparent">
            AI Assistant
          </span>
        )}
        <button
          onClick={() => setCollapsed(!collapsed)}
          className="rounded-lg p-2 text-neutral-500 hover:bg-neutral-100 dark:hover:bg-neutral-800"
        >
          <FiMenu size={18} />
        </button>
      </div>

      <div className="px-3">
        <button
          onClick={onNewChat}
          className="flex w-full items-center justify-center gap-2 rounded-xl bg-gradient-to-r from-brand-600 to-brand-500 px-3 py-2 text-sm font-medium text-white shadow-sm transition hover:opacity-90"
        >
          <FiPlus size={16} />
          {!collapsed && 'New Chat'}
        </button>
      </div>

      {!collapsed && (
        <div className="px-3 pt-3">
          <div className="flex items-center gap-2 rounded-lg border border-neutral-200 bg-white px-2 py-1.5 dark:border-neutral-800 dark:bg-neutral-900">
            <FiSearch size={14} className="text-neutral-400" />
            <input
              value={query}
              onChange={(e) => setQuery(e.target.value)}
              placeholder="Search chats"
              className="w-full bg-transparent text-sm outline-none placeholder:text-neutral-400"
            />
          </div>
        </div>
      )}

      <div className="mt-2 flex-1 space-y-1 overflow-y-auto px-2 py-2">
        <AnimatePresence>
          {filtered.map((chat) => (
            <motion.div
              key={chat.id}
              initial={{ opacity: 0 }}
              animate={{ opacity: 1 }}
              exit={{ opacity: 0 }}
              onClick={() => onSelectChat(chat.id)}
              className={`group flex cursor-pointer items-center justify-between rounded-lg px-2 py-2 text-sm transition ${
                activeChatId === chat.id
                  ? 'bg-brand-50 text-brand-700 dark:bg-brand-600/20 dark:text-brand-300'
                  : 'text-neutral-600 hover:bg-neutral-100 dark:text-neutral-300 dark:hover:bg-neutral-900'
              }`}
            >
              {editingId === chat.id ? (
                <input
                  autoFocus
                  value={editValue}
                  onChange={(e) => setEditValue(e.target.value)}
                  onBlur={() => commitEdit(chat.id)}
                  onKeyDown={(e) => e.key === 'Enter' && commitEdit(chat.id)}
                  onClick={(e) => e.stopPropagation()}
                  className="w-full bg-transparent outline-none"
                />
              ) : (
                <span className="truncate">{!collapsed ? chat.title : chat.title[0]}</span>
              )}

              {!collapsed && (
                <div className="hidden shrink-0 items-center gap-1 group-hover:flex">
                  <button
                    onClick={(e) => {
                      e.stopPropagation()
                      onTogglePin(chat.id)
                    }}
                  >
                    <FiStar size={13} className={chat.pinned ? 'fill-yellow-400 text-yellow-400' : ''} />
                  </button>
                  <button
                    onClick={(e) => {
                      e.stopPropagation()
                      startEdit(chat)
                    }}
                  >
                    <FiEdit2 size={13} />
                  </button>
                  <button
                    onClick={(e) => {
                      e.stopPropagation()
                      onDeleteChat(chat.id)
                    }}
                  >
                    <FiTrash2 size={13} className="text-red-400 hover:text-red-500" />
                  </button>
                </div>
              )}
            </motion.div>
          ))}
        </AnimatePresence>
      </div>

      <div className="border-t border-neutral-200 p-3 dark:border-neutral-800">
        <button
          onClick={() => setDarkMode(!darkMode)}
          className="mb-2 flex w-full items-center gap-2 rounded-lg px-2 py-2 text-sm text-neutral-500 hover:bg-neutral-100 dark:hover:bg-neutral-900"
        >
          {darkMode ? <FiSun size={16} /> : <FiMoon size={16} />}
          {!collapsed && (darkMode ? 'Light mode' : 'Dark mode')}
        </button>
        {!collapsed && user && (
          <div className="flex items-center justify-between px-1">
            <span className="truncate text-xs text-neutral-500">{user.name}</span>
            <button onClick={onLogout} className="text-neutral-400 hover:text-red-500">
              <FiLogOut size={14} />
            </button>
          </div>
        )}
      </div>
    </motion.div>
  )
}
