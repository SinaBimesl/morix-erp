import './generate-contract.mjs';
import { execFileSync } from 'node:child_process';
import { mkdtempSync, readFileSync, rmSync } from 'node:fs';
import { tmpdir } from 'node:os';
import { resolve, dirname } from 'node:path';
import { fileURLToPath } from 'node:url';
const root = resolve(dirname(fileURLToPath(import.meta.url)), '..');
const temp = mkdtempSync(resolve(tmpdir(), 'morix-contract-check-'));
try {
  const target = resolve(temp, 'schema.d.ts');
  execFileSync(process.execPath, [
    resolve(root, 'node_modules/openapi-typescript/bin/cli.js'),
    resolve(root, '../docs/openapi.v1.json'),
    '-o',
    target,
  ]);
  if (readFileSync(target, 'utf8') !== readFileSync(resolve(root, 'src/api/schema.d.ts'), 'utf8'))
    throw new Error('OpenAPI types drift. Run npm run api:generate.');
  console.log('OpenAPI generated types match the reviewed backend snapshot.');
} finally {
  rmSync(temp, { recursive: true });
}
