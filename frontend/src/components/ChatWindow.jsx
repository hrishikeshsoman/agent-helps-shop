import Message from './Message'

function Spinner() {
  return (
    <div className="msg-row bot">
      <div className="spinner">
        <span /><span /><span />
      </div>
    </div>
  )
}

export default function ChatWindow({ messages, loading, bottomRef, onAddToCart }) {
  return (
    <div className="chat-window">
      {messages.map((msg, i) => (
        <Message key={i} message={msg} onAddToCart={onAddToCart} />
      ))}
      {loading && <Spinner />}
      <div ref={bottomRef} />
    </div>
  )
}
