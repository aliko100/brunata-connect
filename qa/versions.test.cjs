const assert = require('node:assert/strict')
const test = require('node:test')
const { readFileSync } = require('node:fs')
const { join } = require('node:path')

test('App configuration, integration and latest changelog entry agree', () => {
  const read = name => readFileSync(join(__dirname, '..', name), 'utf8')
  const {version} = JSON.parse(read('custom_components/brunata_connect/manifest.json'))
  assert.match(version, /^[0-9]+\.[0-9]+\.[0-9]+(?:-RC[1-9][0-9]*)?$/)
  const config = read('brunata_connect/config.yaml').match(/^version:\s*"([^"]+)"$/m)
  const latest = read('brunata_connect/CHANGELOG.md').match(/^## (\S+) /m)
  assert.equal(config?.[1], version)
  assert.equal(latest?.[1], version)
})
