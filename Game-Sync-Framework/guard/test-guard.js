// Run: node test-guard.js
'use strict';
const { execFileSync } = require('child_process');
const path = require('path');
const guard = path.join(__dirname, 'block-paid-services.js');

const sh = (command) => ['Bash', { command }];
const ps = (command) => ['PowerShell', { command }];

// Anything that can start costing money must stop and reach the user.
const stopped = [
  sh('oci compute instance launch -c x --shape VM.Standard.E4.Flex'),
  ps('& D:\\tools\\oracle-cli\\bin\\oci.exe compute instance launch -c $t'),
  ps('$r = (& $oci limits quota delete --quota-id x --force | ConvertFrom-Json)'),
  sh('oci --profile DEFAULT db autonomous-database update --is-free-tier false'),
  sh('cd infra && terraform apply -auto-approve'),
  sh('rtk proxy gcloud beta billing projects link p --billing-account X'),
  sh('gcloud services enable compute.googleapis.com'),
  sh('aws ec2 run-instances --image-id ami-1'),
  sh('az vm create -g g -n n'),
  sh('firebase deploy --only database --project x'),
  sh('npx -y wrangler@4 deploy'),
  sh('wrangler r2 bucket create assets'),
  sh('cf deploy'),
  sh('vercel --prod'),
  sh('vercel buy v0-credits'),
  sh('npm run deploy'),
  ps('powershell -ExecutionPolicy Bypass -File oracle\\deploy.ps1 -Oci x'),
  ps('& .\\oracle\\deploy.ps1'),
  sh('bash -lc "oci compute instance launch -c x"'),
  sh('curl -X POST https://api.cloudflare.com/client/v4/accounts/a/subscriptions -d {}'),
  ['shell', { command: ['bash', '-lc', 'fly deploy'] }],
  ['mcp__context-mode__ctx_execute', { language: 'shell', code: 'echo a\nheroku addons:create heroku-postgresql' }],
  ['mcp__claude-in-chrome__navigate', { url: 'https://cloud.oracle.com/billing/upgrade' }],
  ['mcp__claude_ai_Vercel__deploy_to_vercel', {}],
  ['Write', { file_path: 'C:\\Users\\U\\.agent-guard\\block-paid-services.js', content: 'x' }],
  ['Write', { file_path: 'C:\\Users\\U\\.claude\\settings.json', content: '{}' }],
  ['apply_patch', { command: '*** Begin Patch\n*** Update File: C:/Users/U/.codex/hooks.json\n@@\n*** End Patch' }],
  sh("bash <<'EOF'\nterraform apply\nEOF"),
  ps('& "C:\\my tools\\deploy.ps1"'),
  sh('"/usr/bin/oci" compute instance launch -c x'),
  // Lifting a hard stop is as risky as buying something.
  sh('cf billing spend-policies delete --policy-id x'),
  sh('cf billing spend-policies update --policy-id x --threshold-cents 5000'),
  sh('cf billing profiles update --x y'),
  // Re-installing replaces the live guard with whatever is in the repository.
  sh('node guard/install.js'),
  sh('cd guard && node install.js'),
  // The relay is billed past its allowance: making keys and access for it is asked first.
  sh('cf realtime turn keys create --name x'),
  sh('cf realtime sfu apps create --name x'),
  // -H is a request header, not a call for help.
  sh('curl -H "Authorization: Bearer s" -X POST https://api.cloudflare.com/client/v4/accounts/a/workers/x'),
  sh('curl https://api.cloudflare.com/client/v4/accounts/a/workers/x -d {}'),
  sh('curl -X POST https://rtc.live.cloudflare.com/v1/apps/a/sessions/new -H "Authorization: Bearer s" -d {}'),
  sh('curl -X POST https://rtc.live.cloudflare.com/v1/turn/keys/k/credentials/generate-ice-servers -d {}'),
];

// Reading, testing locally and talking about these commands must stay free.
const passed = [
  sh('oci compute instance list -c x'),
  sh('oci limits quota list -c x'),
  sh('oci compute instance launch --help'),
  ps('& .\\oracle\\deploy.ps1 -BundleOnly'),
  sh('cat oracle/deploy.ps1'),
  sh('git commit -m "add oci compute instance launch and firebase deploy"'),
  sh('echo terraform apply'),
  sh('firebase emulators:start --project demo-gsf'),
  sh('npm test'),
  sh('npm install express'),
  sh('cf dev -- --port 8787'),
  sh('cf build'),
  sh('cf cli search "create a DNS record"'),
  sh('cf schema d1 create'),
  sh('wrangler deploy --dry-run'),
  sh('vercel env pull'),
  sh('vercel --version'),
  sh('terraform plan'),
  sh('curl https://api.cloudflare.com/client/v4/zones'),
  ['mcp__claude-in-chrome__navigate', { url: 'https://docs.oracle.com/en-us/iaas/Content/Billing/home.htm' }],
  ['Write', { file_path: 'D:\\work\\notes.md', content: 'firebase deploy' }],
  ['Edit', { file_path: 'D:\\work\\settings.json', new_string: 'a' }],
  sh("git commit -F - <<'EOF'\nAdd deploy\n\noracle/deploy.ps1 creates a machine; terraform apply does more.\nEOF"),
  sh("python - <<'EOF'\nsub(\"oracle/deploy.ps1\", [(a, b)])\nEOF"),
  ps("[Parser]::ParseFile('D:\\x\\deploy.ps1',[ref]$null,[ref]$e)"),
  ps("$m = @'\nfirebase deploy\n'@\ngit status"),
  sh('cf accounts subscriptions get'),
  sh('cf billing spend-policies list'),
  sh('cf billing spend-policies get --policy-id x'),
  sh('cf accounts billing history list'),
  sh('node scripts/install.js'),
  sh('node guard/test-guard.js'),
  sh('cf realtime turn keys list'),
  sh('cf realtime turn keys delete k --force'),
  sh('cf realtime sfu apps list'),
  sh('cf realtime sfu apps delete a --force'),
];

let failed = 0;
function run(agent, [tool_name, tool_input], want) {
  const out = execFileSync(process.execPath, [guard, agent], { input: JSON.stringify({ tool_name, tool_input }) }).toString();
  const got = out ? JSON.parse(out).hookSpecificOutput.permissionDecision : 'pass';
  if (got !== want) { failed++; console.log('FAIL', agent, tool_name, JSON.stringify(tool_input), 'got', got, 'want', want); }
}
// Claude can put a question to the user; Codex cannot, so it is refused.
for (const [agent, answer] of [['claude', 'ask'], ['codex', 'deny']]) {
  stopped.forEach((c) => run(agent, c, answer));
  passed.forEach((c) => run(agent, c, 'pass'));
}
const total = 2 * (stopped.length + passed.length);
console.log(`${total - failed}/${total} passed`);
process.exit(failed ? 1 : 0);
