import { useEffect, useRef, useState } from 'react'
import Header from './components/Header'
import ChatWindow from './components/ChatWindow'
import Chips from './components/Chips'
import InputBar from './components/InputBar'

// ── Session ID (persisted in localStorage) ──────────────────────────────────
function getSessionId() {
  let id = localStorage.getItem('shop_session_id')
  if (!id) {
    id = crypto.randomUUID()
    localStorage.setItem('shop_session_id', id)
  }
  return id
}

const SESSION_ID = getSessionId()

const WELCOME = {
  role: 'bot',
  text:
    'Hi there! I\'m your personal shopping assistant.\n\n' +
    'I can help you find products, filter by price, manage your cart, and checkout.\n\n' +
    'Try one of the suggestions below or type anything to get started!',
  products: [],
}

const CHIPS = [
  { label: '👋 Hello',        msg: 'Hello!' },
  { label: '👟 Sneakers',     msg: 'Show me sneakers' },
  { label: '🧥 Jackets',      msg: 'Show me jackets' },
  { label: '👗 Dresses',      msg: 'Show me dresses' },
  { label: '💸 Under €50',    msg: 'Show items under 50' },
  { label: '🛒 My cart',      msg: 'Show my cart' },
]

export default function App() {
  const [messages, setMessages]     = useState([WELCOME])
  const [cartCount, setCartCount]   = useState(0)
  const [loading, setLoading]       = useState(false)
  const [chipsVisible, setChipsVisible] = useState(true)
  const bottomRef = useRef(null)

  // Scroll to bottom whenever messages change
  useEffect(() => {
    bottomRef.current?.scrollIntoView({ behavior: 'smooth' })
  }, [messages, loading])

  // Refresh cart badge on mount
  useEffect(() => {
    fetch('/api/cart', { headers: { 'X-Session-ID': SESSION_ID } })
      .then(r => r.json())
      .then(data => {
        const count = data.items?.reduce((s, i) => s + i.quantity, 0) ?? 0
        setCartCount(count)
      })
      .catch(() => {})
  }, [])

  async function sendMessage(text) {
    text = text.trim()
    if (!text || loading) return

    setChipsVisible(false)
    setMessages(prev => [...prev, { role: 'user', text, products: [] }])
    setLoading(true)

    try {
      const res = await fetch('/api/chat', {
        method: 'POST',
        headers: {
          'Content-Type': 'application/json',
          'X-Session-ID': SESSION_ID,
        },
        body: JSON.stringify({ message: text }),
      })
      const data = await res.json()

      setMessages(prev => [
        ...prev,
        { role: 'bot', text: data.reply ?? 'Sorry, something went wrong.', products: data.products ?? [] },
      ])
      setCartCount(data.cart_count ?? 0)
    } catch {
      setMessages(prev => [
        ...prev,
        { role: 'bot', text: 'Network error — is the backend running?', products: [] },
      ])
    } finally {
      setLoading(false)
    }
  }

  return (
    <div className="app">
      <Header cartCount={cartCount} onCartClick={() => sendMessage('Show my cart')} />

      <ChatWindow messages={messages} loading={loading} bottomRef={bottomRef} onAddToCart={sendMessage} />

      {chipsVisible && (
        <Chips chips={CHIPS} onSelect={sendMessage} />
      )}

      <InputBar onSend={sendMessage} disabled={loading} />
    </div>
  )
}
