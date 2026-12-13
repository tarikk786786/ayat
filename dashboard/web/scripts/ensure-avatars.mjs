import { mkdirSync, writeFileSync, existsSync } from 'node:fs'
import { dirname, join } from 'node:path'
import { fileURLToPath } from 'node:url'

const root = join(dirname(fileURLToPath(import.meta.url)), '..', '..', 'static', 'os', 'avatars')
mkdirSync(root, { recursive: true })
const readme = join(root, 'README.md')
if (!existsSync(readme)) {
  writeFileSync(
    readme,
    [
      '# AYAT companion VRM (optional)',
      'Place redistributable ayat.vrm here. Missing file → procedural humanoid.',
      '',
    ].join('\n'),
    'utf8',
  )
}
console.log('avatars dir ready:', root)
