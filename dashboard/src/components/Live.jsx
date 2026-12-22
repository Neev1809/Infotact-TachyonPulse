import { useEffect, useState } from 'react'
import FlameGraph from './FlameGraph'

export default function Live({ request, failure }) {
  const [processes, setProcesses] = useState([])
  const [refresh, setRefresh] = useState(0)
  const [problem, setProblem] = useState('')
  const [pid, setPid] = useState('')
  const [target, setTarget] = useState('')
  const [status, setStatus] = useState('Disconnected')
  const [latest, setLatest] = useState(null)
  const [paused, setPaused] = useState(null)
  const [rolling, setRolling] = useState(false)
  const [settings, setSettings] = useState({ interval: 2, rolling: 30 })
  const [search, setSearch] = useState('')
  const [now, setNow] = useState(Date.now)

  useEffect(() => {
    const controller = new AbortController()
    request('processes', controller.signal).then(rows => {
      if (controller.signal.aborted) return
      setProcesses(rows)
      setProblem('')
    }).catch(e => { if (!controller.signal.aborted) setProblem(failure(e)) })
    return () => controller.abort()
  }, [refresh, request, failure])

  useEffect(() => {
    const clock = setInterval(() => setNow(Date.now()), 1000)
    return () => clearInterval(clock)
  }, [])

  useEffect(() => {
    if (!target) return
    let disposed = false
    let timer, socket
    let retries = 0
    function finish(message) {
      disposed = true
      setStatus(message)
      setTarget('')
      setPaused(null)
    }
    function open() {
      socket = new WebSocket('ws://127.0.0.1:8100/ws/live?pid=' + target)
      socket.onmessage = event => {
        if (disposed) return
        const data = JSON.parse(event.data)
        if (data.type === 'snapshot') {
          retries = 0
          setLatest(data)
          setStatus('Live')
        } else if (data.type === 'status') {
          if (data.interval) setSettings(data)
          setStatus(data.message === 'sampling' ? 'Sampling…' : 'Connected')
        } else {
          finish((data.type === 'ended' ? 'Ended' : 'Error') + ' · ' + data.message)
        }
      }
      socket.onclose = event => {
        if (disposed) return
        if (event.code === 1008) return finish('Error · ' + event.reason)
        const delay = [1, 2, 5][retries++]
        if (!delay) return finish('Error · Connection lost. Check the backend and reconnect.')
        setStatus('Reconnecting in ' + delay + ' s')
        timer = setTimeout(open, delay * 1000)
      }
    }
    open()
    return () => {
      disposed = true
      clearTimeout(timer)
      socket.close()
    }
  }, [target])

  function connect() {
    if (!/^[1-9][0-9]{0,9}$/.test(pid) || Number(pid) > 4294967295) {
      setStatus('Error · Enter a valid positive PID.')
      return
    }
    setStatus('Connecting…')
    setLatest(null)
    setPaused(null)
    setSearch('')
    setTarget(pid)
  }

  const snapshot = paused ?? latest
  const view = rolling ? snapshot?.rolling : snapshot?.window
  const age = snapshot && Math.max(0, Math.floor((now - Date.parse(snapshot.timestamp)) / 1000))
  return <>
    <div className="intro"><h1>Live profile</h1>
      <p>Watch a local Python process. Live capture requires an Administrator backend.</p>
    </div>
    <section className="live">
      <select aria-label="Python process" disabled={!!target} value={pid}
        onChange={e => setPid(e.target.value)}>
        <option value="">Select a Python process</option>
        {processes.map(p => <option key={p.pid} value={p.pid}>
          {p.pid} · {p.command} · {new Date(p.start_time * 1000).toLocaleTimeString()}
        </option>)}
      </select>
      <button onClick={() => setRefresh(n => n + 1)}>Refresh processes</button>
      <input aria-label="Manual PID" inputMode="numeric" placeholder="Manual PID" value={pid}
        disabled={!!target} onChange={e => setPid(e.target.value.trim())} />
      <button className="connect" disabled={!!target} onClick={connect}>Connect</button>
      <button disabled={!target} onClick={() => {
        setTarget(''); setStatus('Disconnected'); setPaused(null)
      }}>Disconnect</button>
      <output data-state={status.startsWith('Error') ? 'error' : ''}>{status}</output>
      {problem && <span role="alert">{problem}</span>}
    </section>
    <div className="live">
      <button aria-pressed={!rolling} onClick={() => setRolling(false)}>Last {settings.interval} s</button>
      <button aria-pressed={rolling} onClick={() => setRolling(true)}>Last {settings.rolling} s</button>
      <button disabled={!target || !latest} onClick={() => setPaused(paused ? null : latest)}>
        {paused ? 'Resume' : 'Pause'}
      </button>
      {view && <span>{paused && 'Paused · '}Updated {age} {age === 1 ? 'second' : 'seconds'} ago · {view.tree.value.toLocaleString()} samples · #{snapshot.seq}</span>}
      {snapshot?.rejected_rows > 0 && <span role="alert">{snapshot.rejected_rows} invalid rows skipped in latest window</span>}
    </div>
    {view && <div className="layout">
      <section aria-label="Live chart">
        <input type="search" aria-label="Search frames" placeholder="Search frames…" value={search}
          onChange={e => setSearch(e.target.value)} />
        <FlameGraph tree={view.tree} search={search} />
      </section>
      <section className="blockers">
        <h2>Likely blockers</h2>
        <p>Select a candidate to search its sampled frame.</p>
        {!view.blockers.length && <p>No matching call paths.</p>}
        <div className="list">{view.blockers.map(hit =>
          <button key={JSON.stringify(hit.stack)} onClick={() => setSearch(hit.stack.at(-1))}>
            <code>{hit.leaf_function}</code><strong>{hit.percent_of_total.toFixed(2)}%</strong>
            <span>{hit.samples.toLocaleString()} samples · {hit.basis}</span>
            <span>{hit.stack.at(-1)}</span>
          </button>)}</div>
      </section>
    </div>}
  </>
}
