// Reads tool/lectures/*.md and rbd/*.py. Writes web/index.html, plus lectures/*.md for reading on GitHub.
import { marked } from 'marked';
import fs from 'fs';
const root = new URL('..', import.meta.url).pathname, esc = s => s.replace(/&/g, '&amp;').replace(/</g, '&lt;').replace(/>/g, '&gt;');
const read = p => fs.readFileSync(root + p, 'utf8');
const tint = s => esc(s).replace(/("""[\s\S]*?""")|(#.*)/g, '<i>$&</i>');
function grab(file, names) { // copy functions out of the tested source, so page and library cannot differ
  const L = read(file).split('\n');
  return names.split(',').map(n => { const m = n.split('.').pop(), i = L.findIndex(l => new RegExp(`^\\s*(def|class) ${m}\\b`).test(l)); if (i < 0) throw Error(file + ' ' + n);
    const ind = L[i].match(/^\s*/)[0].length; let j = i + 1; while (/\($|,$/.test(L[j - 1]) && !/:$/.test(L[j - 1])) j++; while (j < L.length && (L[j].trim() === '' || L[j].match(/^\s*/)[0].length > ind)) j++;
    return L.slice(i, j).map(l => l.slice(ind)).join('\n').trimEnd(); }).join('\n\n');
}
const code = (name, body) => `<div class="code"><div class="cap"><span>${name}</span><button type="button" class="copy">Copy</button></div><pre>${tint(body)}</pre></div>`;
function md(src) {
  const keep = [], hold = h => `@@${keep.push(h) - 1}@@`;
  src = src.replace(/\{\{code (\S+)#(\S+)\}\}/g, (_, f, n) => hold(code(f, grab(f, n))))
    .replace(/```python\n([\s\S]*?)\n```/g, (_, body) => hold(code('ScriptLab', body)))
    .replace(/\{\{demo (\w+)\|([^|]*)\|([^}]*)\}\}/g, (_, id, lab, cap) => hold(`<figure class="demo" data-demo="${id}" data-label="${esc(lab)}"><figcaption>${esc(cap)}</figcaption></figure>`))
    .replace(/<svg[\s\S]*?<\/svg>/g, s => hold(s.replace(/\n/g, '')))
    .replace(/`[^`\n]+`/g, s => hold(`<code>${esc(s.slice(1, -1))}</code>`))
    .replace(/\$\$([\s\S]*?)\$\$/g, (_, t) => hold(`<div class="mm">${esc(t.trim())}</div>`))
    .replace(/\$([^$\n]+?)\$([.,;:?)]*)/g, (_, t, p) => hold(p && t.length < 40 ? `<span class="nw"><span class="m">${esc(t)}</span>${p}</span>` : `<span class="m">${esc(t)}</span>${p}`));
  let h = marked.parse(src); for (let k = 0; k < 3; k++) h = h.replace(/@@(\d+)@@/g, (_, i) => keep[i]);
  return h.replace(/<p>(<(?:div|figure)[\s\S]*?<\/(?:div|figure)>)<\/p>/g, '$1').replace(/<table>/g, '<div class="tbl"><table>').replace(/<\/table>/g, '</table></div>');
}
const parts = [['The language of motion', 1, 4], ['Dynamics', 5, 8], ['Contact and friction', 9, 10], ['Control', 11, 13]];
let out = '', toc = [];
const files = fs.readdirSync(root + 'tool/lectures').filter(f => f.endsWith('.md')).sort();
const meta = files.map(f => { const s = read('tool/lectures/' + f), [, t, lead, body] = s.match(/^# (.*)\n> (.*)\n([\s\S]*)$/); return { t, lead, body }; });
meta.forEach((m, i) => { const n = i + 1, prev = meta[i - 1], next = meta[i + 1];
  out += `\n<section class="view" id="l${n}" data-title="${esc(m.t)}" hidden>\n<div class="top"><div class="wrap"><p class="num">Lecture ${n} of ${meta.length}</p><h1>${esc(m.t)}</h1><p class="lead">${esc(m.lead)}</p></div></div>\n<article class="wrap">\n${md(m.body)}\n</article>\n<nav class="step wrap" aria-label="Next and previous lecture">${prev ? `<a href="#l${i}"><small>Previous</small>${esc(prev.t)}</a>` : '<span></span>'}${next ? `<a href="#l${n + 1}" class="nx"><small>Next</small>${esc(next.t)}</a>` : `<a href="#code" class="nx"><small>Next</small>Full Python source</a>`}</nav></section>`; });
const mods = ['rbd/lie.py', 'rbd/model.py', 'rbd/dynamics.py', 'rbd/derivatives.py', 'rbd/contact.py', 'rbd/simulate.py', 'rbd/variational.py', 'rbd/control.py', 'rbd/held.py', 'rbd/flexible.py', 'rbd/trajopt.py', 'rbd/robots.py', 'examples/quadruped_stand.py', 'examples/quadruped_trot.py', 'tests/test_rbd.py'];
out += `\n<section class="view" id="code" hidden><div class="top"><div class="wrap"><h1>Full Python source</h1><p class="lead">The package needs only NumPy. Every function shown in the lectures is copied from these files.</p></div></div><article class="wrap"><p>Put the files in the folders shown, then run <code>python tests/test_rbd.py</code> and <code>python examples/quadruped_stand.py</code>. Add an empty <code>rbd/__init__.py</code>.</p>${mods.map(f => `<details class="src"><summary>${f}</summary>${code(f, read(f).trimEnd())}</details>`).join('')}</article></section>`;
const list = parts.map(([t, a, b]) => `<div class="part"><h3>${t}</h3><ol start="${a}">${meta.slice(a - 1, b).map((m, i) => `<li value="${a + i}"><a href="#l${a + i}"><b>${esc(m.t)}</b><span>${esc(m.lead)}</span></a></li>`).join('')}</ol></div>`).join('');
let html = read('tool/template.html').replace(/\$([^$\n<]+?)\$/g, (_, t) => `<span class="m">${esc(t)}</span>`).replace('<div id="toc"></div>', () => `<div id="toc">${list}</div>`).replace('<!--LECTURES-->', () => out)
  .replace('<nav id="jump" aria-label="Lectures"></nav>', () => `<nav id="jump" aria-label="Lectures">${meta.map((m, i) => `<a href="#l${i + 1}" title="${esc(m.t)}" aria-label="Lecture ${i + 1}: ${esc(m.t)}">${i + 1}</a>`).join('')}<a href="#code">Code</a></nav>`);
fs.writeFileSync(root + 'web/index.html', html); console.log((html.length / 1024).toFixed(0), 'KB'); if (/@@\d/.test(html)) throw Error('placeholder left');

// GitHub edition: code pasted in, figures as SVG files, simulations as captions, math in GitHub's literal math syntax.
const light = { '--force': '#c4142b' };
const plain = t => t.replace(/\\operatorname\b/g, '\\mathrm'); // GitHub refuses \operatorname
fs.rmSync(root + 'lectures', { recursive: true, force: true }); fs.mkdirSync(root + 'lectures/figures', { recursive: true });
files.forEach((f, i) => {
  let k = 0; const keep = [], hold = h => `@@${keep.push(h) - 1}@@`;
  const link = (j, word) => meta[j] ? `[${word}: ${meta[j].t}](${files[j]})` : '';
  const nav = [link(i - 1, 'Previous'), '[Contents](../README.md)', link(i + 1, 'Next')].filter(Boolean).join(' · ');
  let s = read('tool/lectures/' + f)
    .replace(/\{\{code (\S+)#(\S+)\}\}/g, (_, p, n) => hold(`From [\`${p}\`](../${p}):\n\n\`\`\`python\n${grab(p, n)}\n\`\`\``))
    .replace(/\{\{demo (\w+)\|([^|]*)\|([^}]*)\}\}/g, (_, id, lab, cap) => `> **Simulation: ${lab}.** ${cap}\n>\n> Runs in \`web/index.html\`, lecture ${i + 1}.`)
    .replace(/<figure>\s*(<svg[\s\S]*?<\/svg>)\s*<figcaption>([\s\S]*?)<\/figcaption>\s*<\/figure>/g, (_, svg, cap) => {
      const name = `${f.slice(0, 2)}-${++k}.svg`, alt = svg.match(/aria-label="([^"]*)"/)[1], [, , w, h] = svg.match(/viewBox="([^"]*)"/)[1].split(/\s+/);
      const out = svg.replace(/var\((--[\w-]+)\)/g, (_, v) => { if (!light[v]) throw Error('colour ' + v); return light[v]; })
        .replace('<svg ', `<svg xmlns="http://www.w3.org/2000/svg" width="${w * 1.5}" height="${h * 1.5}" color="#17150f" font-family="sans-serif" `).replace('>', '><rect width="100%" height="100%" fill="#fff" stroke="none"/>');
      fs.writeFileSync(root + 'lectures/figures/' + name, out + '\n'); return `![${alt}](figures/${name})\n\n*${cap}*`; })
    .replace(/<\/?aside>\n*/g, '')
    .replace(/`[^`\n]+`/g, hold)
    .replace(/\$\$([\s\S]*?)\$\$/g, (_, t) => hold('```math\n' + plain(t).trim() + '\n```'))
    .replace(/\$([^$\n]+?)\$/g, (_, t) => hold('$`' + plain(t) + '`$'));
  for (let n = 0; n < 3; n++) s = s.replace(/@@(\d+)@@/g, (_, j) => keep[j]);
  if (/@@\d|\{\{(code|demo)|<svg|\$\$/.test(s)) throw Error('left over in ' + f);
  fs.writeFileSync(root + 'lectures/' + f, `<!-- Generated by tool/build.mjs from tool/lectures/${f}. Edit that file. -->\n${s.trim()}\n\n---\n\n${nav}\n`);
});
