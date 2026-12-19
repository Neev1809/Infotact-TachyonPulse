import { useEffect, useState } from 'react'
import FlameGraph from './components/FlameGraph'

async function request(path, signal) {
  const response = await fetch('http://localhost:8100/api/' + path, { signal })
  if (!response.ok) throw new Error((await response.json()).detail)
  return response.json()
}

function failure(error) {
  return error instanceof TypeError ? 'Backend not running. Start python -m tachyonpulse serve.' : error.message
}

export default function App() {
  const [files, setFiles] = useState([])
  const [file, setFile] = useState('')
  const [tree, setTree] = useState(null)
  const [error, setError] = useState('')
  const [search, setSearch] = useState('')
  const [refresh, setRefresh] = useState(0)

  useEffect(() => {
    const controller = new AbortController()
    request('files', controller.signal).then(names => {
      if (controller.signal.aborted) return
      setFiles(names)
      if (!names.length) setError('No folded profiles in evidence. Capture with --format collapsed.')
      setFile(names[0] ?? '')
    }).catch(e => { if (!controller.signal.aborted) setError(failure(e)) })
    return () => controller.abort()
  }, [refresh])

  useEffect(() => {
    if (!file) return
    const controller = new AbortController()
    const query = '?file=' + encodeURIComponent(file)
    request('flamegraph' + query, controller.signal).then(data => {
      if (!controller.signal.aborted) setTree(data)
    }).catch(e => { if (!controller.signal.aborted) setError(failure(e)) })
    return () => controller.abort()
  }, [file])

  function choose(name) {
    setTree(null)
    setSearch('')
    setError('')
    setFile(name)
  }

  return <>
    <header><div>
      <svg width="36" height="32" viewBox="0 0 36 32" aria-hidden="true">
        <path d="M1 17h8l5-12 7 23 5-16 3 5h6" fill="none" stroke="#5ce0c6" strokeWidth="3" strokeLinejoin="round"/>
      </svg>
      TachyonPulse <small>Local profiles</small>
    </div></header>
    <main>
      <div className="intro">
        <div><h1>Flamegraph</h1>
          <p>Width shows each call path’s share of the recorded samples.</p>
        </div>
        <div className="controls">
          <select aria-label="Evidence file" value={file} disabled={!files.length}
            onChange={e => choose(e.target.value)}>
            {files.map(name => <option key={name}>{name}</option>)}
          </select>
          <button onClick={() => { choose(''); setFiles([]); setRefresh(n => n + 1) }}>Refresh</button>
        </div>
      </div>
      {error ? <section role="alert">{error}</section> : !tree ?
        <section role="status">Loading profile…</section> :
        <div className="layout">
          <section aria-label="Profile chart">
            <input type="search" placeholder="Search frames…" aria-label="Search frames"
              value={search} onChange={e => setSearch(e.target.value)} />
            <FlameGraph tree={tree} search={search} />
          </section>
        </div>}
    </main>
  </>
}
