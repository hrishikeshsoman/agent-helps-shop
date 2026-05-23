import ProductCard from './ProductCard'

/** Render **bold** markdown and newlines inside a bubble. */
function RichText({ text }) {
  return text.split('\n').map((line, i, arr) => {
    const parts = line.split(/(\*\*[^*]+\*\*)/g)
    return (
      <span key={i}>
        {parts.map((part, j) =>
          part.startsWith('**') && part.endsWith('**')
            ? <strong key={j}>{part.slice(2, -2)}</strong>
            : part
        )}
        {i < arr.length - 1 && <br />}
      </span>
    )
  })
}

export default function Message({ message, onAddToCart }) {
  const isUser = message.role === 'user'
  return (
    <>
      <div className={`msg-row ${isUser ? 'user' : 'bot'}`}>
        <div className="bubble">
          <RichText text={message.text} />
        </div>
      </div>

      {!isUser && message.products?.length > 0 && (
        <div className="cards-row">
          {message.products.map(p => (
            <ProductCard key={p.id} product={p} onAddToCart={onAddToCart} />
          ))}
        </div>
      )}
    </>
  )
}
