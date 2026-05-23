export default function ProductCard({ product, onAddToCart }) {
  return (
    <div className="product-card">
      <div className="card-category">{product.category}</div>
      <div className="card-name">{product.name}</div>
      <div className="card-price">€{Number(product.price).toFixed(2)}</div>
      <div className="card-desc">{product.description}</div>
      <button className="card-add-btn" onClick={() => onAddToCart(`add ${product.name}`)}>
        Add to Cart
      </button>
    </div>
  )
}
