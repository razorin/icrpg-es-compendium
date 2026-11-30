// Desempaqueta packs/* (LevelDB) a packs-src/* (JSON) usando @foundryvtt/foundryvtt-cli.
// Uso: node scripts/unpack.mjs [nombre-pack-opcional]

import fs from 'fs';
import path from 'path';
import { extractPack } from '@foundryvtt/foundryvtt-cli';

const PACK_SRC = 'packs';
const PACK_DEST = 'packs-src';
const target = process.argv[2] ?? null;

if (!fs.existsSync(PACK_SRC)) {
  console.error(`No existe ${PACK_SRC}.`);
  process.exit(1);
}

const folders = fs
  .readdirSync(PACK_SRC, { withFileTypes: true })
  .filter((d) => d.isDirectory())
  .filter((d) => !target || d.name === target)
  .map((d) => d.name);

for (const folder of folders) {
  const src = path.join(PACK_SRC, folder);
  const dest = path.join(PACK_DEST, folder);
  console.log(`Extrayendo ${folder}...`);
  await extractPack(src, dest, { folders: true, log: false });
}
console.log('Hecho.');
