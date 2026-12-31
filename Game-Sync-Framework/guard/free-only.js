// The account-side stop for Cloudflare and Firebase (Oracle: oracle/free-only.ps1).
// Usage: node free-only.js [--check] [--keep-keys]     needs `cf` and `firebase` signed in
//
// Cloudflare: makes sure a spend limit blocks Workers and Durable Objects at
// one cent. No limit covers Realtime (TURN relay and SFU): without a TURN key or
// SFU app nothing can be billed, so EVERY ONE IS DELETED unless --check or
// --keep-keys is given. Firebase has no limit either: the stop is that no project
// has a billing account, which is checked here. Exit code 1 means something can bill.
'use strict';
const { spawnSync } = require('child_process');
const path = require('path');

const checkOnly = process.argv.includes('--check');
const keepKeys = checkOnly || process.argv.includes('--keep-keys');
let problems = 0;
const problem = (text) => { problems++; console.log(`  PROBLEM  ${text}`); };

function tool(command) {
  const run = spawnSync(command, { shell: true, encoding: 'utf8' });
  const text = (run.stdout || '').trim();
  if (run.status !== 0) throw new Error((run.stderr || text || `exit code ${run.status}`).trim().slice(0, 300));
  return text;
}

/** Runs a command line tool and reads the JSON it prints. */
function json(command) {
  const text = tool(command);
  if (!text) throw new Error(`no output from: ${command}`);
  return JSON.parse(text);
}

/** Relay and SFU traffic is billed past 1,000 GB a month once a card is on file. */
function realtime() {
  for (const [what, command] of [['TURN key', 'realtime turn keys'], ['SFU app', 'realtime sfu apps']]) {
    const list = () => json(`cf ${command} list`);
    let left = list();
    if (left.length && !keepKeys) {
      for (const { uid } of left) {
        if (!/^[\w-]+$/.test(uid)) throw new Error(`a ${what} has an unexpected id`);
        try {
          tool(`cf ${command} delete ${uid} --force`);
        } catch (error) {
          console.log(`  could not delete a ${what}: ${error.message.replace(/[0-9a-f]{32}/g, '<id>')}`);
        }
      }
      console.log(`  asked to delete ${left.length} ${what}(s)`);
      left = list(); // a delete that was not carried out can still exit 0
    }
    if (!left.length) console.log(`  no ${what}, so none can be billed`);
    else {
      problem(`${left.length} ${what}(s): traffic past 1,000 GB a month is billed. Keep one only while the ` +
        'deployed Worker in cloud/ watches it');
    }
  }
}

function cloudflare() {
  console.log('Cloudflare');
  realtime(); // first, so that nothing else failing can keep a key alive
  const subscriptions = json('cf accounts subscriptions get');
  // A price of 0 is not "free": pay-as-you-go plans bill by use.
  const billing = subscriptions.filter((s) => Number(s.price) > 0 || s.intent === 'PAYGO' ||
    s.component_values?.some((c) => c.kind === 'usage'));
  if (billing.some((s) => s.rate_plan?.id === 'calls_paid')) {
    console.log('  Realtime bills by use: it costs nothing only while there is no TURN key or SFU app');
  }
  const paid = billing.filter((s) => s.rate_plan?.id !== 'calls_paid');
  if (paid.length) problem(`subscriptions that can charge: ${paid.map((s) => s.rate_plan?.public_name || s.id).join(', ')}`);
  else console.log('  no other subscription can charge: the free plan fails requests instead');

  const policies = json('cf billing spend-policies list');
  for (const product of ['workers', 'durable_objects']) {
    const has = () => json('cf billing spend-policies list')
      .some((p) => p.product_id === product && p.action === 'usage_block' && p.enabled);
    if (policies.some((p) => p.product_id === product && p.action === 'usage_block' && p.enabled)) {
      console.log(`  ${product}: blocked past its spend limit`);
      continue;
    }
    if (checkOnly) { problem(`${product}: no spend limit that blocks`); continue; }
    try {
      json(`cf billing spend-policies create --name gsf-free-only-${product} --action usage_block --product-id ${product} --threshold-cents 1 --enabled`);
      if (has()) console.log(`  ${product}: spend limit created, blocks at one cent`);
      else problem(`${product}: the limit was accepted but is not listed`);
    } catch (error) {
      // A free account has nothing to limit yet, and may be refused.
      console.log(`  ${product}: could not create a limit: ${error.message.replace(/[0-9a-f]{32}/g, '<account>')}`);
      if (paid.length) problem(`${product}: paid and not limited`);
      else console.log('  run this again straight after any upgrade');
    }
  }
}

async function firebase() {
  console.log('Firebase');
  const projects = json('firebase projects:list --json').result;
  // firebase-tools has no command that shows billing, so use its own library
  // and its own sign-in.
  const lib = path.join(spawnSync('npm root -g', { shell: true, encoding: 'utf8' }).stdout.trim(), 'firebase-tools', 'lib');
  const auth = require(path.join(lib, 'auth'));
  const options = {};
  auth.setActiveAccount(options, auth.getGlobalDefaultAccount());
  await require(path.join(lib, 'requireAuth')).requireAuth(options);
  const billing = require(path.join(lib, 'gcp', 'cloudbilling'));
  for (const { projectId } of projects) {
    if (await billing.checkBillingEnabled(projectId)) {
      problem(`${projectId}: has a billing account (Blaze). Unlink it in the console, under Usage and billing`);
    } else console.log(`  ${projectId}: no billing account, cannot charge`);
  }
  if (!projects.length) console.log('  no projects');
}

(async () => {
  for (const [name, check] of [['Cloudflare', cloudflare], ['Firebase', firebase]]) {
    try { await check(); } catch (error) { problem(`${name} could not be checked: ${error.message}`); }
  }
  console.log(problems ? `${problems} problem(s)` : 'nothing here can charge you as it stands');
  process.exit(problems ? 1 : 0);
})();
