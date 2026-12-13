// Usage: python evaluate.py --gate | node check_gate.mjs /path/to/gate.mjs
import { readFileSync } from 'node:fs'
import { pathToFileURL } from 'node:url'
import assert from 'node:assert/strict'

const { decideUse } = await import(pathToFileURL(process.argv[2]))
const records = readFileSync(0, 'utf8').trim().split('\n').map(line => JSON.parse(line))
assert.equal(new Set(records.map(r => r.record_id)).size, 412)
assert.equal(records.length, 412)
let checked = 0
for (const record of records) {
  for (const purpose of ['public_display', 'shared_index', 'model_training', 'historical_benchmark']) {
    assert.equal(decideUse(record, purpose).status, 'deny')
    checked++
  }
}
console.log(checked, 'denied pending explicit permission')
