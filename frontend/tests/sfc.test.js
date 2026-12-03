import assert from 'node:assert/strict'
import { readFileSync, readdirSync } from 'node:fs'
import { dirname, join, relative } from 'node:path'
import { fileURLToPath } from 'node:url'
import { describe, it } from 'node:test'

import { compileScript, compileTemplate, parse } from '@vue/compiler-sfc'

const srcDir = fileURLToPath(new URL('../src', import.meta.url))

function vueFiles(dir, found = []) {
  for (const entry of readdirSync(dir, { withFileTypes: true })) {
    const fullPath = join(dir, entry.name)
    if (entry.isDirectory()) {
      vueFiles(fullPath, found)
    } else if (entry.name.endsWith('.vue')) {
      found.push(fullPath)
    }
  }
  return found
}

const files = vueFiles(srcDir).sort()

describe('Vue single-file components', () => {
  it('finds the application components', () => {
    assert.ok(files.length >= 10, `expected at least 10 components, got ${files.length}`)
  })

  for (const file of files) {
    it(`compiles ${relative(srcDir, file)}`, () => {
      const source = readFileSync(file, 'utf8')
      const { descriptor, errors } = parse(source, { filename: file })
      assert.deepEqual(errors, [])

      if (descriptor.script || descriptor.scriptSetup) {
        const script = compileScript(descriptor, { id: relative(srcDir, file) })
        assert.ok(script.content.length > 0)
      }

      if (descriptor.template) {
        const template = compileTemplate({
          source: descriptor.template.content,
          filename: file,
          id: relative(srcDir, file),
        })
        assert.deepEqual(template.errors, [])
      }
    })
  }
})
