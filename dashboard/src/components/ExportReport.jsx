import { useState } from 'react'

// Recover terminal counts, including samples that stopped at an internal frame.
function folded(tree) {
  const rows = []
  function visit(node, path) {
    let self = node.value
    for (const child of node.children) {
      self -= child.value
      visit(child, [...path, child.name])
    }
    if (self > 0) rows.push(path.join(';') + ' ' + self)
  }
  visit(tree, [])
  return rows
}

export default function ExportReport({ tree, ...source }) {
  const [status, setStatus] = useState('')
  async function download() {
    setStatus('Preparing…')
    try {
      const response = await fetch('/api/report', {
        method: 'POST', headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify(tree ? { ...source, rows: folded(tree) } : source)
      })
      if (!response.ok) throw new Error('Export failed (' + response.status + '). Check the profile.')
      const blob = await response.blob()
      const anchor = document.createElement('a')
      anchor.href = URL.createObjectURL(blob)
      anchor.download = 'tachyonpulse.html'
      anchor.click()
      setTimeout(() => URL.revokeObjectURL(anchor.href), 30000)
      setStatus((blob.size > 3145728 ? 'Large report · ' : '') + (blob.size / 1024).toFixed(1) + ' KiB · Review before sharing')
    } catch (error) {
      setStatus(error.message)
    }
  }
  return <div><button className="primary" disabled={status === 'Preparing…'} onClick={download}>
    <svg width="17" height="17" viewBox="0 0 24 24" aria-hidden="true" fill="none" stroke="currentColor" strokeWidth="2"><path d="M12 3v12m-5-5 5 5 5-5M4 15v5h16v-5"/></svg>
    Export report</button>
    {status && <p role="status">{status}</p>}</div>
}
