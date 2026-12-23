import {readFileSync,writeFileSync} from 'node:fs';
import {bake} from './score.mjs';
const [source,target]=process.argv.slice(2);
writeFileSync(target,JSON.stringify(bake(JSON.parse(readFileSync(source,'utf8')))),{flag:'wx'});
