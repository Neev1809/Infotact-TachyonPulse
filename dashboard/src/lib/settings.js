import { useEffect, useState } from 'react'

export function parameter(key) {
  return new URLSearchParams(location.search).get(key) ?? ''
}

export function saveSettings(values) {
  const url = new URL(location.href)
  for (const [key, value] of Object.entries(values)) {
    if (value) url.searchParams.set(key, value)
    else url.searchParams.delete(key)
  }
  history.replaceState(null, '', url)
}

export function useSearch() {
  return useState(() => parameter('q'))
}

export function useFile(key, fallback, files) {
  const [file, setFile] = useState(() => files.includes(parameter(key)) ? parameter(key) : fallback)
  useEffect(() => { saveSettings({ [key]: file }) }, [file, key])
  return [file, setFile]
}
