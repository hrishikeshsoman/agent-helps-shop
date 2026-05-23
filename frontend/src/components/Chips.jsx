export default function Chips({ chips, onSelect }) {
  return (
    <div className="chips-row">
      {chips.map(c => (
        <button key={c.msg} className="chip" onClick={() => onSelect(c.msg)}>
          {c.label}
        </button>
      ))}
    </div>
  )
}
