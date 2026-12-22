const fs = require('node:fs');
const path = require('node:path');
const root = path.resolve(__dirname, '..');
process.chdir(root);
const candidates = [process.env.TYPESCRIPT_PATH,
  process.env.COCOS_EDITOR_PATH && path.join(process.env.COCOS_EDITOR_PATH, 'resources/app.asar.unpacked/node_modules/typescript'),
  'typescript', 'D:/CocosCreator/v3.8.8/resources/app.asar.unpacked/node_modules/typescript'].filter(Boolean);
let ts;
for (const candidate of candidates) { try { ts = require(candidate); break; } catch {} }
if (!ts) throw new Error('未找到 TypeScript。请设置 COCOS_EDITOR_PATH 为 Creator 安装目录，或设置 TYPESCRIPT_PATH。');

if (process.argv.includes('--typecheck')) {
  const config = ts.readConfigFile(path.join(root, 'tsconfig.json'), ts.sys.readFile);
  if (config.error) throw new Error(ts.flattenDiagnosticMessageText(config.error.messageText, '\n'));
  const parsed = ts.parseJsonConfigFileContent(config.config, ts.sys, root);
  const program = ts.createProgram(parsed.fileNames, { ...parsed.options, noEmit: true, skipLibCheck: true });
  const diagnostics = [...parsed.errors, ...ts.getPreEmitDiagnostics(program)];
  if (diagnostics.length) {
    console.error(ts.formatDiagnosticsWithColorAndContext(diagnostics, {
      getCanonicalFileName: p => p, getCurrentDirectory: () => root, getNewLine: () => '\n',
    }));
    process.exitCode = 1;
  } else console.log('PASS Cocos TypeScript typecheck');
} else {
  require.extensions['.ts'] = (module, filename) => {
    const output = ts.transpileModule(fs.readFileSync(filename, 'utf8'), {
      compilerOptions: { target: ts.ScriptTarget.ES2018, module: ts.ModuleKind.CommonJS }, fileName: filename,
    });
    module._compile(output.outputText, filename);
  };
  require('../tests/model.cjs');
  require('../tests/progress.cjs');
  require('../tests/tomb.cjs');
  require('../tests/story.cjs');
  require('../tests/level-config.cjs');
  require('../tests/level-list.cjs');
  require('../tests/collection-ui.cjs');
  require('../tests/scene-span.cjs');
  require('../tests/signin-ui.cjs');
  require('../tests/blocker-feedback.cjs');
}
