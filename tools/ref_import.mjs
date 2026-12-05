// SPDX-License-Identifier: GPL-3.0-only
// Copyright (C) 2026 Joakim (joakimskurk)
// The reference's own import (parseMidi, importSong, buildChart), taken from reference/vavehero.html as it is:
// tools/mid2vavehero.mjs makes the built-in songs with it, tools/gen_vhsong.mjs puts it on the installer's page.
//   IMPORT_SRC   its source, a function body that returns { parseMidi, importSong, buildChart, PATCHSET }
//   R            that, run here
//   SONG_FILES   the built-in songs' .mid files, in the reference's order
import { readFileSync } from 'node:fs';
import { fileURLToPath } from 'node:url';
import { dirname, join } from 'node:path';

export const ROOT = join(dirname(fileURLToPath(import.meta.url)), '..');
const html = readFileSync(join(ROOT, 'reference/vavehero.html'), 'utf8');
function piece(start, end) {                            // the reference's source from one marker to the next
  const a = html.indexOf(start), b = html.indexOf(end, a + start.length);
  if (a < 0 || b < 0) throw new Error(`reference: no ${start} .. ${end}`);
  return html.slice(a, b);
}
function grabLine(name) {                               // `const NAME = ...;` on one line
  const m = html.match(new RegExp(`^const ${name} = .*$`, 'm'));
  if (!m) throw new Error(`reference: no const ${name}`);
  return m[0];
}
function grabBlock(head) {                              // `const NAME = {...};` or `function NAME(...) {...}` spanning lines
  const at = html.indexOf(head);
  if (at < 0) throw new Error(`reference: no ${head}`);
  let i = html.indexOf('{', at), depth = 0;
  for (; i < html.length; i++) { if (html[i] === '{') depth++; else if (html[i] === '}' && --depth === 0) break; }
  return html.slice(at, i + 1) + ';';
}
const src = [
  grabLine('clamp'), grabLine('mod12'), grabLine('pad'), grabLine('BLACK_S'), grabLine('S2P'), grabLine('WHITE_SEMI'),
  grabLine('LEVELS'), grabBlock('const PATCHSET = '), grabLine('KS_TOP'), grabLine('patchOf'), grabBlock('const DRUMKIT = '),
  piece('const CHMAP = ', 'const SONGS = [];'),
  grabLine('octAt'), grabBlock('function buildChart('),
  'return { parseMidi, importSong, buildChart, PATCHSET };',
].join('\n');
export const IMPORT_SRC = src;
export const R = new Function(src)();
const blob = html.match(/\/\*@SONGS\*\/window.VAVEHERO_SONGS = (\[.*?\]);\/\*SONGS@\*\//s);
export const SONG_FILES = JSON.parse(blob[1]).map(s => s.file);

