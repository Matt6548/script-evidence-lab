// Offline unit-level view logic. Deliberately does not launch a browser.
import { readFileSync } from 'node:fs'
import { runInNewContext } from 'node:vm'
import assert from 'node:assert/strict'
const markup = readFileSync(process.argv[2], 'utf8')
const code = markup.match(/<script>([\s\S]*)<\/script>/)[1]
const element = () => ({
  children: [], style: {}, value: 'ru',
  appendChild(node) { this.children.push(node) },
  setAttribute(key, value) { this[key] = String(value) }
})
const nodes = Object.fromEntries([...markup.matchAll(/ id="([a-z0-9]+)"/g)].map(m => [m[1],element()]))
const document = { getElementById: key => nodes[key], createElement:element, documentElement: {} }
runInNewContext(code,{document},{timeout:2000})
let checked = 0
for (const lang of ['en','ru','uz']) {
  nodes.lang.value=lang
  nodes.lang.onchange()
  assert.equal(document.documentElement.lang,lang)
  for (const [i,expected] of ['0.8641','0.7771','0.7725'].entries()) {
    nodes.choices.children[i].onclick()
    assert.equal(nodes.value.textContent,expected)
    assert.ok(nodes.warning.textContent.length>30)
    assert.equal(nodes.align.disabled,i!==2)
    const original=nodes.first.src
    nodes.gray.onclick()
    assert.notEqual(nodes.first.src,original)
    nodes.gray.onclick()
    nodes.zoom.onclick()
    assert.match(nodes.second.style.transform,/scale\(1.65\)/)
    nodes.zoom.onclick()
    if (i===2) {
      nodes.align.onclick()
      assert.match(nodes.second.style.transform,/rotate\(-90deg\)/)
    }
    checked++
  }
}
console.log(checked,'language/rank states OK (logic only)')
