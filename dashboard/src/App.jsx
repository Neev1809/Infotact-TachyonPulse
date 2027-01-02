import { useEffect, useMemo, useState } from 'react'
import SearchGraph from './components/SearchGraph'
import ExportReport from './components/ExportReport'
import { parameter, saveSettings, useSearch } from './lib/settings'

import Tasks from './components/Tasks'
import { summarize } from './lib/profile'
import Compare from './components/Compare'
import Live from './components/Live'
import Snapshots from './components/Snapshots'
import History from './components/History'

const icons = {
  Warning: 'M12 3 2 21h20L12 3ZM12 9v5m0 3v1',
  'Single profile': 'M3 19h18M4 15h4v-4H4zM10 15h4V5h-4zM16 15h4V8h-4z',
  Compare: 'M3 6h17l-4-4M21 18H4l4 4M4 6v5M20 18v-5',
  Live: 'M2 12h5l3-8 4 16 3-8h5',
  Snapshots: 'M3 6h5l2-3h4l2 3h5v14H3zM16 13a4 4 0 1 1-8 0 4 4 0 1 1 8 0',
  History: 'M3 11a9 9 0 1 1 2 7M3 4v7h6M12 7v6l4 2',
  Async: 'M5 6a2 2 0 1 0 0 .1M5 8v8a2 2 0 1 0 2 2M5 10q0 4 6 4t6-6M17 4a2 2 0 1 0 0 4 2 2 0 1 0 0-4',
  Refresh: 'M20 10a8 8 0 1 0-1 7M20 4v6h-6'
}
function Icon({ name }) {
  return <svg aria-hidden="true" width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="1.8" strokeLinecap="round" strokeLinejoin="round"><path d={icons[name]}/></svg>
}

async function request(path, signal) {
  const response = await fetch('/api/' + path, { signal })
  if (!response.ok) throw new Error((await response.json()).detail)
  return response.json()
}

function failure(error) {
  return error instanceof TypeError ? 'Backend not running. Start python -m tachyonpulse serve.' : error.message
}

export default function App() {
  const [mode, setMode] = useState(() => ['Compare','Live','Snapshots','History','Async'].includes(parameter('mode')) ? parameter('mode') : 'Single profile')
  const [files, setFiles] = useState([])
  const [file, setFile] = useState('')
  const [tree, setTree] = useState(null)
  const [error, setError] = useState('')
  const [search, setSearch] = useSearch()
  useEffect(() => { saveSettings({ mode, file: file || parameter('file') }) }, [mode, file])
  const [hits, setHits] = useState([])
  const summary = useMemo(() => tree && summarize(tree), [tree])
  const [active, setActive] = useState(null)
  const [refresh, setRefresh] = useState(0)

  useEffect(() => {
    const controller = new AbortController()
    request('files', controller.signal).then(names => {
      if (controller.signal.aborted) return
      setFiles(names)
      if (!names.length) setError('Files have no samples. No folded profiles in evidence. Capture with --format collapsed.')
      setFile(names.includes(parameter('file')) ? parameter('file') : names.includes('chaotic-samples.txt') ? 'chaotic-samples.txt' : names[0] ?? '')
    }).catch(e => { if (!controller.signal.aborted) setError(failure(e)) })
    return () => controller.abort()
  }, [refresh])

  useEffect(() => {
    if (!file || !['Single profile','Async'].includes(mode)) return
    const controller = new AbortController()
    const query = '?file=' + encodeURIComponent(file)
    Promise.all(['flamegraph', 'blockers'].map(route =>
      request(route + query, controller.signal))).then(([data, records]) => {
      if (controller.signal.aborted) return
      setTree(data)
      setHits(records)
    }).catch(e => { if (!controller.signal.aborted) setError(failure(e)) })
    return () => controller.abort()
  }, [file, mode])

  function choose(name) {
    setTree(null)
    setActive(null)
    setSearch(parameter('q'))
    setError('')
    setFile(name)
  }

  return <>
    <header><div>
      <svg width="36" height="32" viewBox="0 0 36 32" aria-hidden="true">
        <path d="M1 17h8l5-12 7 23 5-16 3 5h6" fill="none" stroke="#5ce0c6" strokeWidth="3" strokeLinejoin="round"/>
      </svg>
      <b>TachyonPulse</b>
      <nav aria-label="Mode">
        {['Single profile', 'Compare', 'Live', 'Async', 'Snapshots', 'History'].map(name =>
          <button key={name} aria-pressed={mode === name}
            onClick={() => { if (name !== mode) { setMode(name); if (files.length) choose(file) } }}><Icon name={name}/>{name}</button>)}
      </nav>
      <small>Local workspace</small>
    </div></header>
    <main>
      {mode === 'Compare' && <button className="refresh" onClick={() => { choose(''); setFiles([]); setRefresh(n => n + 1) }}><Icon name="Refresh"/> Refresh</button>}
      {mode === 'History' ? <History request={request} failure={failure} /> :
        mode === 'Snapshots' ? <Snapshots request={request} failure={failure} /> :
        mode === 'Live' ? <Live request={request} failure={failure} /> :
        mode === 'Compare' ? (error ? <section role="alert">{error}</section> :
        !files.length ? <section role="status">Loading profiles…</section> :
        <Compare files={files} request={request} failure={failure} />) : <>
      <div className="intro">
        <div><h1>{mode === 'Async' ? 'Async profile' : 'Flamegraph'}</h1>
          <p>{mode === 'Async' ? 'Inspect task markers recorded in a saved profile.' : 'Explore call paths and find where your application spends time.'}</p>
        </div>
        <div className="controls">
          <select aria-label="Evidence file" value={file} disabled={!files.length}
            onChange={e => choose(e.target.value)}>
            {files.map(name => <option key={name}>{name}</option>)}
          </select>
          <button aria-label="Refresh" title="Refresh profiles" onClick={() => { choose(''); setFiles([]); setRefresh(n => n + 1) }}><Icon name="Refresh"/></button>
          {tree && <ExportReport file={file} />}
        </div>
      </div>
      {error ? <section role="alert">{error}</section> : !tree ?
        <section role="status">Loading profile…</section> :
        mode === 'Async' ? <Tasks tree={tree} hits={hits}
          example={files.includes('async-tasks.txt') ? () => choose('async-tasks.txt') : null}
          inspect={marker => {
          saveSettings({ regex: 0, filter: 0, min: 0 })
          setSearch(marker); setMode('Single profile')
        }}/> : <>
        <div className="metrics">
          {[[ 'Recorded samples', tree.value, 'Live' ], ['Distinct stacks', summary.stacks, 'Single profile'],
            ['Likely blockers', hits.length, 'Warning'], ['Async tasks', summary.tasks.length, 'Async']].map(([label, count, icon]) =>
            <div key={label}><i><Icon name={icon}/></i><div>{label}<strong>{count.toLocaleString('en-US')}</strong></div></div>)}
        </div>
        <div className="layout">
          <section aria-label="Profile chart">
            <h2>Call stacks</h2>
            <SearchGraph tree={tree} search={search} path={active?.stack}
              setSearch={value => { setActive(null); setSearch(value) }} />
          </section>
          <section className="blockers">
            <h2>Likely blockers</h2>
            <p>Select a path to highlight its share of all samples.</p>
            {!hits.length && <p>No matching call paths.</p>}
            <div className="list">
              {hits.map((hit, index) => <button key={index} aria-pressed={active === hit}
                onClick={() => { setSearch(''); setActive(active === hit ? null : hit) }}>
                <code>{hit.leaf_function}</code>
                <strong>{hit.percent_of_total.toFixed(2)}%</strong>
                <span className="meter"><i style={{width: hit.percent_of_total + '%'}}/></span>
                <span>{hit.samples.toLocaleString('en-US')} samples · {hit.basis} · {hit.attribution}</span>
              </button>)}
            </div>
            {active && <><h3>Stack from leaf to root</h3>
              <ol>{[...active.stack].reverse().map((s, i) =>
                <li key={i}><code>{s}</code></li>)}</ol></>}
          </section>
        </div></>}
      </>}
    </main>
  </>
}
