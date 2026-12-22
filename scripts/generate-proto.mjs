// Generates the Python and TypeScript code from proto/drive.proto: node scripts/generate-proto.mjs [python]
// protoc comes from grpcio-tools, the TypeScript plugin from the frontend's node_modules.
import { execFileSync } from 'node:child_process';
import { mkdirSync, writeFileSync } from 'node:fs';
import { fileURLToPath } from 'node:url';
import { join } from 'node:path';

const root = fileURLToPath(new URL('..', import.meta.url));
const windows = process.platform === 'win32';
const python = process.argv[2] ?? join(root, 'backend/.venv', windows ? 'Scripts/python.exe' : 'bin/python');
const plugin = join(root, 'frontend/node_modules/.bin', windows ? 'protoc-gen-es.cmd' : 'protoc-gen-es');
const pythonOut = join(root, 'backend/drive_replay/gen');
const tsOut = join(root, 'frontend/src/app/gen');

mkdirSync(pythonOut, { recursive: true });
mkdirSync(tsOut, { recursive: true });
execFileSync(python, [
  '-m', 'grpc_tools.protoc',
  `--proto_path=${join(root, 'proto')}`,
  `--python_out=${pythonOut}`,
  `--pyi_out=${pythonOut}`,
  `--plugin=protoc-gen-es=${plugin}`,
  `--es_out=${tsOut}`,
  '--es_opt=target=ts',
  'drive.proto',
], { stdio: 'inherit' });
writeFileSync(join(pythonOut, '__init__.py'), '');
console.log('Generated', pythonOut, 'and', tsOut);
