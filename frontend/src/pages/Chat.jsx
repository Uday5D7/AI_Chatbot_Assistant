/**
 * Main chat page: loads the user's chats, manages which one is active,
 * and wires Sidebar + ChatWindow together with the backend API.
 */
import { useEffect, useState } from 'react'
import api from '../api/axios'
import Sidebar from '../components/Sidebar'
import ChatWindow from '../components/ChatWindow'
import { useAuth } from '../context/AuthContext'

export default function Chat() {
  const [chats, setChats] = useState([])
  const [activeChatId, setActiveChatId] = useState(null)
  const [messages, setMessages] = useState([])
  const [collapsed, setCollapsed] = useState(false)
  const [darkMode, setDarkMode] = useState(true)
  const { user, logout } = useAuth()

  useEffect(() => {
    document.documentElement.classList.toggle('dark', darkMode)
  }, [darkMode])

  useEffect(() => {
    loadChats()
  }, [])

  async function loadChats() {
    const res = await api.get('/chats')
    setChats(res.data)
    if (res.data.length > 0 && !activeChatId) {
      selectChat(res.data[0].id)
    }
  }

  async function selectChat(chatId) {
    setActiveChatId(chatId)
    const res = await api.get(`/chats/${chatId}/messages`)
    setMessages(res.data)
  }

  async function handleNewChat() {
    const res = await api.post('/chats', { title: 'New Chat' })
    setChats((prev) => [res.data, ...prev])
    setActiveChatId(res.data.id)
    setMessages([])
  }

  async function handleDeleteChat(chatId) {
    await api.delete(`/chats/${chatId}`)
    setChats((prev) => prev.filter((c) => c.id !== chatId))
    if (activeChatId === chatId) {
      setActiveChatId(null)
      setMessages([])
    }
  }

  async function handleRenameChat(chatId, title) {
    const res = await api.patch(`/chats/${chatId}`, { title })
    setChats((prev) => prev.map((c) => (c.id === chatId ? res.data : c)))
  }

  async function handleTogglePin(chatId) {
    const res = await api.patch(`/chats/${chatId}/pin`)
    setChats((prev) =>
      prev
        .map((c) => (c.id === chatId ? res.data : c))
        .sort((a, b) => Number(b.pinned) - Number(a.pinned) || new Date(b.updated_at) - new Date(a.updated_at))
    )
  }

  return (
    <div className="flex h-screen bg-neutral-50 text-neutral-900 dark:bg-neutral-950 dark:text-neutral-100">
      <Sidebar
        chats={chats}
        activeChatId={activeChatId}
        onSelectChat={selectChat}
        onNewChat={handleNewChat}
        onDeleteChat={handleDeleteChat}
        onRenameChat={handleRenameChat}
        onTogglePin={handleTogglePin}
        collapsed={collapsed}
        setCollapsed={setCollapsed}
        darkMode={darkMode}
        setDarkMode={setDarkMode}
        user={user}
        onLogout={logout}
      />
      {activeChatId ? (
        <ChatWindow chatId={activeChatId} initialMessages={messages} />
      ) : (
        <div className="flex flex-1 items-center justify-center text-neutral-400">
          <button
            onClick={handleNewChat}
            className="rounded-xl bg-gradient-to-r from-brand-600 to-brand-500 px-5 py-2.5 text-sm font-medium text-white"
          >
            Start a new chat
          </button>
        </div>
      )}
    </div>
  )
}
