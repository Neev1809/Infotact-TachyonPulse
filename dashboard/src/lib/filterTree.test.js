import { expect, test } from 'vitest'
import { filterTree } from './filterTree'

const leaf = (name, value) => ({ name, value, children: [] })
const root = { name: 'root', value: 100, children: [
  { name: 'Work', value: 60, children: [leaf('Work', 20), leaf('cache', 30)] },
  leaf('idle', 40)
] }

test('matches each terminal weight once, including recursive and partial paths', () => {
  const result = filterTree(root, { query: 'work' })
  expect(result.percent).toBe(60)
  expect(result.stacks).toBe(3)
  expect(result.tree.value).toBe(100)
  expect(result.tree.children[0].hit).toBe(true)
})

test('keeps ancestors and removes nonmatching siblings', () => {
  const result = filterTree(root, { query: 'cache', filter: true })
  expect(result.tree.value).toBe(30)
  expect(result.tree.children[0].children.map(c => c.name)).toEqual(['cache'])
  expect(root.children).toHaveLength(2)
})

test('regex, case, no matches and validation', () => {
  expect(filterTree(root, { query: '^w.rk$', regex: true }).percent).toBe(60)
  expect(filterTree(root, { query: 'work', sensitive: true, filter: true }).tree.value).toBe(0)
  for (const query of ['[', 'a'.repeat(129)]) {
    expect(filterTree(root, { query, regex: true }).error).toContain('Invalid regex')
  }
})

test('minimum uses original weight and includes exact boundary', () => {
  const result = filterTree(root, { minimum: 30 })
  expect(result.tree.value).toBe(80)
  expect(result.percent).toBe(80)
  expect(filterTree(leaf('root', 0), {}).percent).toBe(0)
})
