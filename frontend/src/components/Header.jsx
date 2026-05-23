export default function Header({ cartCount, onCartClick }) {
  return (
    <header className="header">
      <div className="header-brand">
        <div className="logo">🛍</div>
        <span>Shop Assistant</span>
      </div>
      <button className="cart-btn" onClick={onCartClick}>
        🛒 Cart
        {cartCount > 0 && <span className="cart-badge">{cartCount}</span>}
      </button>
    </header>
  )
}
