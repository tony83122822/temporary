// Copies the guard to ~/.agent-guard and registers it as a pre-tool hook for
// Claude Code and Codex. Safe to run again. Each settings file is backed up once
// as <name>.bak-paidguard before its first change.
// Usage: node install.js
'use strict';
const fs = require('fs');
const os = require('os');
const path = require('path');

const home = os.homedir();
const target = path.join(home, '.agent-guard');
fs.mkdirSync(target, { recursive: true });
fs.copyFileSync(path.join(__dirname, 'block-paid-services.js'), path.join(target, 'block-paid-services.js'));
// The test sits beside other guards' tests, so it gets its own name.
fs.copyFileSync(path.join(__dirname, 'test-guard.js'), path.join(target, 'test-paid-guard.js'));

const quoted = (p) => (p = p.replace(/\\/g, '/'), p.includes(' ') ? `"${p}"` : p);
const agents = [
  { name: 'claude', file: path.join(home, '.claude', 'settings.json'),
    matcher: 'Bash|PowerShell|Monitor|Write|Edit|NotebookEdit|mcp__.*' },
  { name: 'codex', file: path.join(home, '.codex', 'hooks.json'),
    matcher: 'Bash|shell|shell_command|local_shell|exec_command|apply_patch|Edit|Write|mcp__.*' },
];

for (const { name, file, matcher } of agents) {
  if (!fs.existsSync(path.dirname(file))) { console.log(`${name}: not installed here, skipped`); continue; }
  const text = fs.existsSync(file) ? fs.readFileSync(file, 'utf8') : '{}';
  const settings = JSON.parse(text.replace(/^\uFEFF/, ''));
  const list = ((settings.hooks ??= {}).PreToolUse ??= []);
  if (JSON.stringify(list).includes('block-paid-services.js')) { console.log(`${name}: already registered`); continue; }
  list.push({ matcher, hooks: [{ type: 'command',
    command: `${quoted(process.execPath)} ${quoted(path.join(target, 'block-paid-services.js'))} ${name}`, timeout: 30 }] });
  const backup = `${file}.bak-paidguard`;
  if (fs.existsSync(file) && !fs.existsSync(backup)) fs.copyFileSync(file, backup);
  fs.writeFileSync(file, JSON.stringify(settings, null, 2) + '\n');
  console.log(`${name}: registered in ${file}`);
}
console.log('Claude Code: check with /hooks. Codex: open /hooks and trust the new hook, or it is skipped.');
