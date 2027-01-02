import { expect, test } from 'vitest'
import { summarize } from './profile'

test('attributes each terminal count once to the nearest task and includes unmarked samples in the denominator', () => {
  const inner = '<task>:Task-24:0'
  const outer = '<task>:parent:0'
  const tree = {name:'root', value:10, children:[
    {name:outer, value:8, children:[{name:inner, value:6, children:[]}]},
    {name:'idle', value:2, children:[]}
  ]}
  expect(summarize(tree, [{stack:[outer, inner, 'time.sleep'], leaf_function:'time.sleep'}])).toEqual({
    stacks:3, tasks:[
      {marker:inner, count:6, share:60, candidates:['time.sleep']},
      {marker:outer, count:2, share:20, candidates:[]}
    ]
  })
})

test('ordinary stacks cannot manufacture tasks', () => {
  expect(summarize({name:'root', value:0, children:[]})).toEqual({stacks:0, tasks:[]})
})
