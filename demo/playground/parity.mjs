import {readFileSync, writeFileSync} from 'node:fs';
const s = readFileSync(new URL('./index.html', import.meta.url), 'utf8').split('/*rules*/')[1].split('/*end*/')[0];
const f = new Function(s + ';return t=>[!!k101(t),!!k102(t),!!k104(t)]')();
const c = JSON.parse(readFileSync(process.argv[2], 'utf8'));
writeFileSync(process.argv[3], JSON.stringify(c.map(f)));
