// Rebuild the pinned library, without running any upstream lifecycle scripts.
const fs = require('node:fs'), path = require('node:path');
const ts = require('../.work/ts/package/lib/typescript.js');
const root = '.work/damage-calc-1c8d037b818862259d3debbf4ac4ee363b9d8a7a/calc/src';
if (ts.version !== '5.9.3') throw Error('Unexpected TypeScript version');
for (const folder of ['', 'data', 'mechanics']) {
  const dir = path.join(root, folder);
  const out = path.join('.work/dist', folder);
  fs.mkdirSync(out, {recursive:true});
  for (const file of fs.readdirSync(dir).filter(x=>x.endsWith('.ts'))) {
    const source = fs.readFileSync(path.join(dir,file),'utf8');
    const result = ts.transpileModule(source, {compilerOptions:{
      target:ts.ScriptTarget.ES2020, module:ts.ModuleKind.CommonJS,
      newLine:ts.NewLineKind.LineFeed, removeComments:true
    }, reportDiagnostics:true});
    if (result.diagnostics.length) throw Error(file);
    fs.writeFileSync(path.join(out,file.replace(/ts$/, 'js')),result.outputText);
  }
}
