// Limpia y compila packs-src/* a LevelDB binarios en packs/* para Foundry VTT v13+.
// Uso: node scripts/pack.mjs [nombre-pack-opcional]

import fs from 'fs';
import path from 'path';
import { compilePack } from '@foundryvtt/foundryvtt-cli';

const PACK_SRC = 'packs-src';
const PACK_DEST = 'packs';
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

if (folders.length === 0) {
  console.error(target ? `Pack "${target}" no encontrado.` : 'No hay packs en packs-src/.');
  process.exit(1);
}

fs.mkdirSync(PACK_DEST, { recursive: true });

for (const folder of folders) {
  const src = path.join(PACK_SRC, folder);
  const dest = path.join(PACK_DEST, folder);

  if (fs.existsSync(dest)) {
    fs.rmSync(dest, { recursive: true, force: true });
  }
  fs.mkdirSync(dest, { recursive: true });

  console.log(`Compilando ${folder}...`);
  await compilePack(src, dest, { recursive: true, log: false });

  const files = fs.readdirSync(dest);
  const ldbs = files.filter((f) => f.endsWith('.ldb') || f.endsWith('.log'));
  const bytes = ldbs.reduce((acc, f) => acc + fs.statSync(path.join(dest, f)).size, 0);
  if (bytes === 0) {
    console.error(`ERROR: el pack ${folder} quedó vacío.`);
    process.exit(1);
  }
  console.log(`  OK ${folder}: ${files.length} archivo(s), ${(bytes / 1024).toFixed(1)} KB`);
}
