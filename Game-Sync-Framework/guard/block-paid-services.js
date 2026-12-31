// Pre-tool hook for Claude Code and Codex: nothing that can start costing money
// happens without the user. Claude asks the user; Codex cannot ask, so it is
// refused and the user runs the command.
// Usage: node block-paid-services.js <claude|codex>
//
// It reads command text, so it catches honest mistakes, not a determined
// program that calls a provider's API some other way. The hard stops are on the
// account side (free plans, no card, OCI quotas).
'use strict';

const AGENT = process.argv[2] || 'claude';

const SHELL_TOOL = /^(Bash|PowerShell|Monitor|Shell|shell|shell_command|local_shell|exec_command|run_shell_command)$|ctx_(execute|execute_file|batch_execute)$/;
const WRITE_TOOL = /^(Write|Edit|MultiEdit|NotebookEdit)$/;
const GUARDED_FILES = /[\\/]\.agent-guard[\\/]|[\\/]\.(claude|codex)[\\/]+(settings(\.local)?\.json|hooks\.json)$/i;
const BILLING_PAGE = /(cloud\.oracle\.com|dash\.cloudflare\.com|console\.firebase\.google\.com|console\.cloud\.google\.com|portal\.azure\.com|console\.aws\.amazon\.com|vercel\.com)[^\s"']*(billing|upgrade|payment|pricing|\/plans)/i;
const CLOUD_API = /(api\.cloudflare\.com|rtc\.live\.cloudflare\.com|oraclecloud\.com|cloudbilling\.googleapis\.com|serviceusage\.googleapis\.com|management\.azure\.com|api\.vercel\.com|amazonaws\.com)/i;
const CLOUD_MCP = /^mcp__.*(cloudflare|vercel|firebase|gcloud|google.?cloud|aws|azure|oracle|oci|stripe).*__.*(buy|purchase|upgrade|subscribe|billing|deploy|create|enable|provision)/i;
const PAY_SCRIPT = /(^|[\\/])(deploy|provision)[\w-]*\.(ps1|sh|cmd|bat|py|js|mjs)$/i;
const SAFE_FLAG = /^(-h|--help|--dry-run|--what-if|-[Ww]hat[Ii]f|-[Bb]undle[Oo]nly)$/; // -H is a header, not help

/** Removes text that is only data: here-documents (unless fed to a shell) and here-strings. */
function withoutHereText(script) {
  return script
    .replace(/^(.*?)<<-?[ \t]*(['"]?)(\w+)\2(.*)\n[\s\S]*?\n[ \t]*\3[ \t]*$/gm,
      (all, before, quote, word, after) => (/(^|[\s|&;(])(bash|sh|zsh|pwsh|powershell)\b/.test(before + after) ? all : before + after))
    .replace(/@(['"])\r?\n[\s\S]*?\r?\n\1@/g, "''");
}

/** Splits shell text into commands, each a list of words; quotes keep words whole. */
function commands(script) {
  const out = [[]];
  const rx = /"((?:\\.|[^"\\])*)"|'([^']*)'|(\n|;|&&|\|\||\||\(|\)|\{|\}|`)|([^\s"';|(){}`]+)/g;
  for (const m of withoutHereText(script).matchAll(rx)) {
    const words = out[out.length - 1];
    if (m[3] !== undefined) out.push([]);
    else {
      if (!words.length) words.quoted = m[4] === undefined;
      words.push(m[1] ?? m[2] ?? m[4]);
    }
  }
  return out.filter((c) => c.length);
}

const nameOf = (word) => word.split(/[\\/]/).pop().toLowerCase().replace(/@[\w.^~-]+$/, '').replace(/\.(exe|cmd|ps1|bat|sh)$/, '').replace(/^\$/, '');

/** Drops what only wraps the real program: `& `, `$x =`, `sudo`, `npx`, ... */
function unwrap(words) {
  let w = words.slice();
  for (;;) {
    if (!w.length) return w;
    if (w[0] === '&' || w[0] === '.' || /^[A-Za-z_]\w*=/.test(w[0]) || /^\$env:\w+=/i.test(w[0])) w.shift();
    else if (/^\$[\w:]+$/.test(w[0]) && w[1] === '=') w.splice(0, 2);
    else if (/^(sudo|rtk|proxy|time|nohup|env|exec|command|npx|pnpx|bunx|call)(\.cmd|\.exe)?$/i.test(w[0])) {
      w.shift();
      while (w[0] && w[0].startsWith('-')) w.shift();
    } else if (/^(pnpm|yarn|npm)$/i.test(w[0]) && /^(dlx|exec)$/i.test(w[1] || '')) w.splice(0, 2);
    else if (w[0] === 'timeout' && /^\d/.test(w[1] || '')) w.splice(0, 2);
    else return w;
  }
}

/** The subcommand words: what follows the program up to the next flag. */
function subcommands(args) {
  let i = 0;
  while (args[i] && args[i].startsWith('-')) i += args[i].includes('=') ? 1 : 2;
  const words = [];
  while (args[i] && !/^[-<>]/.test(args[i])) words.push(args[i++].toLowerCase());
  return words;
}

const some = (words, rx) => words.some((w) => rx.test(w));

const CLI = {
  oci: (w) => some(w, /^(create|launch|add|enable|upgrade|purchase|subscribe|update|start|resize|restore|clone|move|change-.*|scale.*|create-.*|launch-.*)$/) ||
    (/^(limits|budgets)$/.test(w[0]) && some(w, /^(delete|remove)$/)),
  gcloud: (w) => (w.includes('billing') && !some(w, /^(list|describe)$/)) || some(w, /^(create|deploy|enable|resize|update|add-iam-policy-binding)$/),
  aws: (w) => some(w, /^(create|run|purchase|start|enable|subscribe|modify|allocate|register)-|^deploy$|^mb$/),
  az: (w) => some(w, /^(create|deploy|up|add|update|enable|purchase|scale|start)$/),
  firebase: (w) => some(w, /^deploy$|:(create|deploy|install)$|^ext:configure$/),
  wrangler: (w) => !/^(dev|build|types|docs|login|whoami|tail)$/.test(w[0]) && some(w, /^(deploy|publish|create|subscriptions?|subscribe|purchase|registrar|upgrade)$/),
  cf: (w) => {
    if (/^(dev|build|schema|cli|docs|auth|help)$/.test(w[0])) return false;
    // Changing or removing billing settings can lift a spend limit.
    if (w.includes('billing') && some(w, /^(update|delete)$/)) return true;
    if (some(w, /^(list|get|history|check|search)$/)) return false;
    return some(w, /^(deploy|publish|create|subscriptions?|subscribe|purchase|registrar|upgrade)$/);
  },
  vercel: (w, args) => (!w.length && !args.some((a) => /^(--version|-v)$/.test(a))) ||
    /^(deploy|buy|upgrade|redeploy|promote)$/.test(w[0]) || (/^(integration|domains|blob|storage)$/.test(w[0]) && some(w, /^(add|buy|create|install)$/)),
  terraform: (w) => /^(apply|import)$/.test(w[0]),
  pulumi: (w) => /^(up|import)$/.test(w[0]),
  heroku: (w) => some(w, /^(create|addons:create|addons:upgrade|ps:scale|ps:type|apps:create)$/),
  fly: (w) => some(w, /^(deploy|launch|scale|create)$/),
  doctl: (w) => some(w, /^create$/),
  npm: (w) => w[0] === 'deploy' || (/^run(-script)?$/.test(w[0]) && /^deploy/.test(w[1] || '')),
};
Object.assign(CLI, { tofu: CLI.terraform, flyctl: CLI.fly, pnpm: CLI.npm, yarn: CLI.npm, bun: CLI.npm, cloudflare: CLI.cf });

function paidCommand(words) {
  // `'x/deploy.ps1', ...` is a string in an argument list, not a program being run.
  if (words.quoted && (words.length === 1 || words[1].startsWith(','))) return false;
  const w = unwrap(words);
  if (!w.length) return false;
  const program = nameOf(w[0]);
  const args = w.slice(1);

  if (/^(bash|sh|zsh|pwsh|powershell|cmd|wsl)$/.test(program)) {
    const at = args.findIndex((a) => /^(-c|-lc|-command|\/c|--)$/i.test(a));
    if (at >= 0) return paidScript(args.slice(at + 1).join(' '));
    const file = args.findIndex((a) => !/^[-/]/.test(a) && PAY_SCRIPT.test(a));
    return file >= 0 && !args.some((a) => SAFE_FLAG.test(a));
  }
  if (args.some((a) => SAFE_FLAG.test(a))) return false;
  if (PAY_SCRIPT.test(w[0])) return true;
  if (/^(node|python3?|py)$/.test(program)) return PAY_SCRIPT.test(args.find((a) => !a.startsWith('-')) || '');
  if (/^(curl|wget|iwr|irm|invoke-restmethod|invoke-webrequest)$/.test(program)) {
    const text = args.join(' ');
    const writes = /(^|\s)(-X\s*|--request[ =]|-Method\s+)(POST|PUT|PATCH|DELETE)\b|(^|\s)(-d|--data[\w-]*|-F|--form|-Body)(\s|=|$)/i.test(text);
    return writes && (CLOUD_API.test(text) || /\/(billing|subscriptions)\b/i.test(text));
  }
  return Object.hasOwn(CLI, program) && Boolean(CLI[program](subcommands(args), args));
}

function paidScript(script) {
  return commands(script).some(paidCommand);
}

/** The shell text in a tool's input, whichever field and shape it has. */
function scripts(value, out = []) {
  if (typeof value === 'string') out.push(value);
  else if (Array.isArray(value)) {
    // An argv list: quote the words that hold spaces, so they stay whole.
    if (value.every((x) => typeof x === 'string')) out.push(value.map((x) => (/\s/.test(x) ? `"${x.replace(/"/g, '\\"')}"` : x)).join(' '));
    else value.forEach((x) => scripts(x, out));
  } else if (value && typeof value === 'object') {
    for (const [key, v] of Object.entries(value)) if (/^(command|commands|code|script|cmd)$/.test(key)) scripts(v, out);
  }
  return out;
}

function everyString(value) {
  if (typeof value === 'string') return [value];
  return value && typeof value === 'object' ? Object.values(value).flatMap(everyString) : [];
}

function reason(tool, input, cwd) {
  if (WRITE_TOOL.test(tool)) {
    const file = String(input.file_path || input.notebook_path || input.path || '');
    return GUARDED_FILES.test(file) ? `it changes the guard or the hook settings: ${file}` : null;
  }
  const patch = everyString(input).find((s) => /^\*\*\* Begin Patch/m.test(s));
  if (tool === 'apply_patch' || patch) {
    const files = (patch || '').match(/^\*\*\* (Add File|Update File|Delete File|Move to): .*$/gm) || [];
    const bad = files.find((line) => GUARDED_FILES.test(line));
    return bad ? `it changes the guard or the hook settings: ${bad}` : null;
  }
  if (SHELL_TOOL.test(tool)) {
    for (const script of scripts(input)) {
      // Installing replaces the live guard with the copy in a repository.
      if (/\bnode(\.exe)?["']?\s+[^\n;&|]*install\.js\b/i.test(script) && /(^|[\s\\/"'])(agent-)?guard([\\/\s"';&]|$)/i.test(`${script} ${cwd}`)) {
        return 'it re-installs the guard';
      }
      const command = commands(script).find(paidCommand);
      if (command) return `command: ${command.join(' ').slice(0, 160)}`;
      if (/\.agent-guard/i.test(script) && /(^|[\s;&|])(rm|del|Remove-Item|mv|Move-Item|cp|Copy-Item|Set-Content|Out-File|tee)\b|>/i.test(script)) {
        return 'it changes the guard itself';
      }
    }
    return null;
  }
  if (CLOUD_MCP.test(tool)) return `tool: ${tool}`;
  if (tool.startsWith('mcp__') && /navigate|browser|new_page|batch/i.test(tool)) {
    const page = everyString(input).find((s) => BILLING_PAGE.test(s));
    if (page) return `it opens a billing page: ${page.match(BILLING_PAGE)[0]}`;
  }
  return null;
}

function stop(why) {
  const ask = AGENT === 'claude';
  const message = ask
    ? `This may turn on a paid service or create billable resources (${why}). Approve only if you want that.`
    : `BLOCKED by user policy: this may turn on a paid service or create billable resources (${why}). ` +
      'Do not work around this. Tell the user the exact command and why, so they can run it themselves.';
  process.stdout.write(JSON.stringify({
    hookSpecificOutput: { hookEventName: 'PreToolUse', permissionDecision: ask ? 'ask' : 'deny', permissionDecisionReason: message },
  }));
}

let raw = '';
process.stdin.setEncoding('utf8');
process.stdin.on('data', (chunk) => (raw += chunk));
process.stdin.on('end', () => {
  try {
    const data = JSON.parse(raw.replace(/^\uFEFF/, ''));
    const why = reason(String(data.tool_name || ''), data.tool_input || {}, String(data.cwd || ''));
    if (why) stop(why);
  } catch (error) {
    stop(`the guard could not read the hook input: ${error.message}`);
  }
});
