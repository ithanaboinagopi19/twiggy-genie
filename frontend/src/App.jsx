
import { useState, useRef, useEffect, useCallback } from 'react'
import { motion, AnimatePresence } from 'framer-motion'
import {
  Sparkles, Send, ShoppingBag, ChefHat, Utensils,
  Clock, MapPin, Bot, Zap, ArrowUpRight, Menu, X,
  Leaf, Flame, Star, Package, RefreshCw
} from 'lucide-react'
import axios from 'axios'

import ReactMarkdown from 'react-markdown'
import './message-markdown.css'

const API_URL = import.meta.env.VITE_CHAT_API_URL || 'http://127.0.0.1:8003'
const BACKEND_URL = import.meta.env.VITE_BACKEND_API_URL || 'http://127.0.0.1:8000'
const USER_ID = 1

const suggestions = [
  { icon: Leaf, label: 'Find vegetarian food', prompt: 'Find vegetarian restaurants near Hyderabad' },
  { icon: Flame, label: 'Craving biryani', prompt: 'Find the best biryani options for me' },
  { icon: Zap, label: 'Quick delivery', prompt: 'Find restaurants with quick delivery' },
]

const initialMessages = [
  {
    role: 'assistant',
    content: "Hey there! I'm Twiggy, your personal AI food companion. 🍜\n\nTell me what you're craving, and I'll find the perfect food, explore menus, add items to your cart, and help you place your order!",
  },
]

function App() {
  const [messages, setMessages] = useState(initialMessages)
  const [input, setInput] = useState('')
  const [loading, setLoading] = useState(false)
  const [mobileMenu, setMobileMenu] = useState(false)
  const [cartItems, setCartItems] = useState([])
  const [cartTotal, setCartTotal] = useState(0)
  const [orders, setOrders] = useState([])
  const [sessionId] = useState(() => `user-${Date.now()}`)

  const bottomRef = useRef(null)
  const inputRef = useRef(null)

  // Fetch actual cart data
  const fetchCart = useCallback(async () => {
    try {
      const response = await axios.get(
        `${BACKEND_URL}/cart/${USER_ID}`
      )

      const items = response.data.items || []

      setCartItems(
        items.map(item => ({
          id: item.dish_id,
          name: item.name,
          price: Number(item.price_per_item),
          quantity: item.quantity,
        }))
      )

      setCartTotal(Number(response.data.total_amount || 0))
    } catch (error) {
      console.error('Unable to fetch cart:', error)
    }
  }, [])

  // Fetch user's order history
  const fetchOrders = useCallback(async () => {
    try {
      const response = await axios.get(
        `${BACKEND_URL}/orders/user/${USER_ID}`
      )

      setOrders(response.data.orders || [])
    } catch (error) {
      console.error('Unable to fetch orders:', error)
    }
  }, [])

  // Load cart and orders when app opens
  useEffect(() => {
    fetchCart()
    fetchOrders()
  }, [fetchCart, fetchOrders])

  // Auto-scroll chat
  useEffect(() => {
    bottomRef.current?.scrollIntoView({ behavior: 'smooth' })
  }, [messages, loading])

  // Send messages to Gemini chat API
  const sendMessage = async (text) => {
    const message = text.trim()
    if (!message || loading) return

    setInput('')
    setMessages(prev => [...prev, { role: 'user', content: message }])
    setLoading(true)

    try {
      const response = await axios.post(`${API_URL}/chat`, {
        session_id: sessionId,
        message,
      })

      setMessages(prev => [
        ...prev,
        {
          role: 'assistant',
          content: response.data.reply || 'I am here to help!',
        },
      ])

      // Refresh cart and orders after every chat action
      await fetchCart()
      await fetchOrders()

    } catch (error) {
      const detail = error.response?.data?.detail

      setMessages(prev => [
        ...prev,
        {
          role: 'assistant',
          content: detail
            ? `I ran into a problem: ${detail}`
            : "I couldn't connect to my AI service just now. Please make sure the chat API is running on port 8003, then try again.",
        },
      ])
    } finally {
      setLoading(false)
      inputRef.current?.focus()
    }
  }

  const totalItems = cartItems.reduce(
    (n, item) => n + item.quantity,
    0
  )

  return (
    <div className="app-shell">
      <div className="ambient ambient-one" />
      <div className="ambient ambient-two" />

      <header className="topbar">
        <div className="brand">
          <div className="brand-icon"><ChefHat size={23} /></div>
          <div>
            <div className="brand-name">twiggy<span>genie</span></div>
            <div className="brand-caption">YOUR AI FOOD COMPANION</div>
          </div>
        </div>

        <div className="topbar-center">
          <span className="status-dot" /> AI ASSISTANT ONLINE
        </div>

        <button
          className="mobile-menu-button"
          onClick={() => setMobileMenu(!mobileMenu)}
        >
          {mobileMenu ? <X /> : <Menu />}
        </button>

        <div className="topbar-right">
          <div className="delivery-location">
            <MapPin size={15} />
            <span>Hyderabad, India</span>
          </div>
          <div className="avatar">G</div>
        </div>
      </header>

      <main className="main-layout">
        <section className="chat-section">
          <div className="welcome-heading">
            <motion.div
              className="eyebrow"
              initial={{ opacity: 0, y: 10 }}
              animate={{ opacity: 1, y: 0 }}
            >
              <Sparkles size={14} /> THE FUTURE OF FOOD ORDERING
            </motion.div>

            <motion.h1
              initial={{ opacity: 0, y: 15 }}
              animate={{ opacity: 1, y: 0 }}
              transition={{ delay: 0.1 }}
            >
              Cravings meet <span>intelligence.</span>
            </motion.h1>

            <p>Your personal AI chef, food explorer and ordering assistant.</p>
          </div>

          <div className="chat-card">
            <div className="chat-card-header">
              <div className="assistant-identity">
                <div className="ai-orb"><Sparkles size={21} /></div>
                <div>
                  <strong>Twiggy AI</strong>
                  <span><i className="status-dot" /> Ready to take your order</span>
                </div>
              </div>
              <div className="powered-label">
                <Zap size={13} /> GEMINI POWERED
              </div>
            </div>

            <div className="messages-area">
              <AnimatePresence initial={false}>
                {messages.map((message, index) => (
                  <motion.div
                    key={index}
                    className={`message-row ${message.role}`}
                    initial={{ opacity: 0, y: 12 }}
                    animate={{ opacity: 1, y: 0 }}
                    transition={{ duration: 0.25 }}
                  >
                    {message.role === 'assistant' && (
                      <div className="message-avatar">
                        <Bot size={17} />
                      </div>
                    )}

                    <div className="message-bubble">
                      <div className="message-author">
                        {message.role === 'assistant' ? 'TWIGGY' : 'YOU'}
                      </div>
                      <div className="message-text">
  {message.role === 'assistant' ? (
    <ReactMarkdown>
      {message.content.replace(/\\([*_])/g, '$1')}
    </ReactMarkdown>
  ) : (
    message.content
  )}
</div>
                    </div>
                  </motion.div>
                ))}
              </AnimatePresence>

              {loading && (
                <div className="message-row assistant">
                  <div className="message-avatar"><Bot size={17} /></div>
                  <div className="message-bubble typing-bubble">
                    <div className="message-author">TWIGGY IS THINKING</div>
                    <div className="typing-dots"><i /><i /><i /></div>
                  </div>
                </div>
              )}

              <div ref={bottomRef} />
            </div>

            <div className="suggestions">
              {suggestions.map(({ icon: Icon, label, prompt }) => (
                <button
                  key={label}
                  onClick={() => sendMessage(prompt)}
                  disabled={loading}
                >
                  <Icon size={14} /> {label}
                </button>
              ))}
            </div>

            <form
              className="chat-input-area"
              onSubmit={(event) => {
                event.preventDefault()
                sendMessage(input)
              }}
            >
              <input
                ref={inputRef}
                value={input}
                onChange={event => setInput(event.target.value)}
                placeholder="Tell Twiggy what you're craving..."
                disabled={loading}
              />

              <button
                type="submit"
                className="send-button"
                disabled={!input.trim() || loading}
              >
                <Send size={18} />
              </button>
            </form>

            <div className="input-footnote">
              POWERED BY AI · YOUR FOOD JOURNEY STARTS HERE
            </div>
          </div>
        </section>

        <aside className={`right-sidebar ${mobileMenu ? 'mobile-open' : ''}`}>

          {/* CART SECTION */}
          <div className="sidebar-heading">
            <div>
              <span className="section-kicker">YOUR FOOD SPACE</span>
              <h2>Your cart <ShoppingBag size={20} /></h2>
            </div>

            <span className="cart-count">{totalItems}</span>
          </div>

          <div className="cart-panel">
            {cartItems.length === 0 ? (
              <div className="empty-cart">
                <div className="empty-cart-icon">
                  <ShoppingBag size={27} />
                </div>
                <h3>Your cart is hungry!</h3>
                <p>
                  Ask Twiggy to find delicious food and add your favourites here.
                </p>

                <button onClick={() => {
                  setMobileMenu(false)
                  sendMessage('Find me a delicious vegetarian biryani')
                }}>
                  Explore food <ArrowUpRight size={15} />
                </button>
              </div>
            ) : (
              <div className="cart-items">
                {cartItems.map(item => (
                  <div className="cart-item" key={item.id}>
                    <div className="food-thumb">
                      <Utensils size={20} />
                    </div>

                    <div className="cart-item-info">
                      <strong>{item.name}</strong>
                      <span>₹{item.price.toFixed(2)} each</span>

                      <div className="quantity-controls">
                        <span>Quantity: {item.quantity}</span>
                      </div>
                    </div>

                    <strong className="item-total">
                      ₹{(item.price * item.quantity).toFixed(2)}
                    </strong>
                  </div>
                ))}

                <div className="cart-total">
                  <span>Subtotal</span>
                  <strong>₹{cartTotal.toFixed(2)}</strong>
                </div>

                <p className="cart-note">
                  Ask Twiggy to preview and place your order.
                </p>

                <button
                  className="checkout-button"
                  onClick={() => sendMessage(
                    'Please show me my cart and preview my order'
                  )}
                >
                  Continue with Twiggy <ArrowUpRight size={16} />
                </button>
              </div>
            )}
          </div>

          {/* MY ORDERS SECTION */}
          <div className="orders-section">
            <div className="sidebar-heading">
              <div>
                <span className="section-kicker">ORDER HISTORY</span>
                <h2>My Orders <Package size={19} /></h2>
              </div>

              <span className="cart-count">{orders.length}</span>
            </div>

            {orders.length === 0 ? (
              <div className="empty-orders">
                <Package size={27} />
                <p>No orders yet. Start ordering with Twiggy!</p>
              </div>
            ) : (
              <div className="orders-list">
                {orders.map(order => (
                  <div className="order-card" key={order.order_id}>
                    <div className="order-card-top">
                      <strong>Order #{order.order_id}</strong>

                      <span className={`order-status ${order.status}`}>
                        {order.status}
                      </span>
                    </div>

                    <p className="order-restaurant">
                      <Utensils size={14} /> {order.restaurant}
                    </p>

                    <div className="order-items-list">
                      {order.items.map((item, index) => (
                        <div
                          key={`${item.dish_id}-${index}`}
                          className="order-item"
                        >
                          <span>{item.name} × {item.quantity}</span>
                          <span>
                            ₹{Number(item.subtotal).toFixed(2)}
                          </span>
                        </div>
                      ))}
                    </div>

                    <div className="order-amount">
                      <span>Total amount</span>
                      <strong>
                        ₹{Number(order.total_amount).toFixed(2)}
                      </strong>
                    </div>

                    <div className="order-actions">
                      <button
                        onClick={() => {
                          setMobileMenu(false)
                          sendMessage(
                            `Track my order number ${order.order_id}`
                          )
                        }}
                        disabled={loading}
                      >
                        <MapPin size={14} /> Track
                      </button>

                      {order.status === 'placed' && (
                        <button
                          className="cancel-order-button"
                          onClick={() => {
                            setMobileMenu(false)
                            sendMessage(
                              `Cancel my order number ${order.order_id}`
                            )
                          }}
                          disabled={loading}
                        >
                          <X size={14} /> Cancel
                        </button>
                      )}
                    </div>
                  </div>
                ))}
              </div>
            )}

            <button
              className="refresh-orders-button"
              onClick={() => {
                fetchOrders()
                fetchCart()
              }}
              disabled={loading}
            >
              <RefreshCw size={14} /> Refresh orders
            </button>
          </div>

          {/* SIDEBAR INFORMATION */}
          <div className="perk-card">
            <div className="perk-icon"><Star size={17} /></div>
            <div>
              <strong>Smart food discovery</strong>
              <p>Let AI find meals that match your mood.</p>
            </div>
          </div>

          <div className="delivery-card">
            <div className="delivery-icon"><Clock size={18} /></div>
            <div>
              <strong>Real-time ordering</strong>
              <p>Explore menus and track your orders through chat.</p>
            </div>
          </div>

        </aside>
      </main>

      <footer className="footer">
        <span>© 2026 TWIGGY GENIE</span>
        <span>
          MADE WITH <span className="heart">♥</span> AND A LITTLE AI MAGIC
        </span>
      </footer>
    </div>
  )
}

export default App
