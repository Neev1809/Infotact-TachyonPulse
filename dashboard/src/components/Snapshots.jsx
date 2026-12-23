import { useEffect, useState } from 'react'

function highlighted(text, query) {
  if (!query) return text
  const parts = []
  const source = text.toLowerCase()
  const term = query.toLowerCase()
  let start = 0
  let next
  while ((next = source.indexOf(term, start)) !== -1) {
    parts.push(text.slice(start, next), <mark key={next}>{text.slice(next, next + term.length)}</mark>)
    start = next + term.length
  }
  return [...parts, text.slice(start)]
}

export default function Snapshots({ request, failure }) {
  const [items, setItems] = useState(null)
  const [selected, setSelected] = useState('')
  const [record, setRecord] = useState(null)
  const [error, setError] = useState('')
  const [revision, refresh] = useState(0)
  const [query, setQuery] = useState('')
  useEffect(() => {
    const controller = new AbortController()
    const { signal } = controller
    request('snapshots', signal).then(rows => {
      if (!signal.aborted) {
        setItems(rows)
        setSelected(rows[0]?.name ?? '')
      }
    }).catch(e => { if (!signal.aborted) setError(failure(e)) })
    return () => controller.abort()
  }, [request, failure, revision])

  useEffect(() => {
    if (!selected) return
    const controller = new AbortController()
    const { signal } = controller
    request('snapshots/' + encodeURIComponent(selected), signal).then(data => {
      if (!signal.aborted) setRecord(data)
    }).catch(e => { if (!signal.aborted) setError(failure(e)) })
    return () => controller.abort()
  }, [selected, request, failure])

  return <>
    <div className="intro"><div><h1>Snapshots</h1>
      <p>Private local dumps may contain code and paths. Review before sharing.</p></div>
      <button onClick={() => {
        setError(''); setSelected(''); setRecord(null); setItems(null); refresh(n => n + 1)
      }}>Refresh snapshots</button>
    </div>
    {error && <p role="alert">{error}</p>}
    {items?.length === 0 && <section>No incidents in the local snapshots folder.</section>}
    <div className="snapshot-grid">
      <aside>{items?.map(item =>
        <button key={item.name} aria-pressed={selected === item.name} onClick={() => {
          if (selected !== item.name) { setSelected(item.name); setRecord(null); setError('') }
        }}>
          <strong>PID {item.pid} · {item.failure_type}</strong>
          <span>{new Date(item.timestamp).toLocaleString()}</span>{item.status}
        </button>)}</aside>
      {record && <section>
        <details><summary>Incident metadata · PID {record.metadata.pid}</summary>
          <pre>{JSON.stringify(record.metadata, null, 2)}</pre>
        </details>
        <input type="search" aria-label="Search snapshot" placeholder="Search snapshot…" value={query}
          onChange={e => setQuery(e.target.value)} />
        <pre>{record.text ? highlighted(record.text, query) : 'No dump text available.'}</pre>
      </section>}
    </div>
  </>
}
