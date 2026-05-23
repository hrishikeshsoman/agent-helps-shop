import { useRef } from 'react'

export default function InputBar({ onSend, disabled }) {
  const ref = useRef(null)

  function autoResize() {
    const el = ref.current
    el.style.height = 'auto'
    el.style.height = Math.min(el.scrollHeight, 120) + 'px'
  }

  function handleKeyDown(e) {
    if (e.key === 'Enter' && !e.shiftKey) {
      e.preventDefault()
      submit()
    }
  }

  function submit() {
    const text = ref.current.value.trim()
    if (!text || disabled) return
    onSend(text)
    ref.current.value = ''
    ref.current.style.height = 'auto'
  }

  return (
    <div className="input-bar">
      <div className="input-inner">
        <textarea
          ref={ref}
          rows={1}
          placeholder="Ask me anything about our products…"
          onInput={autoResize}
          onKeyDown={handleKeyDown}
          disabled={disabled}
        />
        <button className="send-btn" onClick={submit} disabled={disabled}>
          <svg width="20" height="20" viewBox="0 0 24 24" fill="none" stroke="currentColor"
               strokeWidth="2.5" strokeLinecap="round" strokeLinejoin="round">
            <line x1="22" y1="2" x2="11" y2="13" />
            <polygon points="22 2 15 22 11 13 2 9 22 2" />
          </svg>
        </button>
      </div>
    </div>
  )
}
