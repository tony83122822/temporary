// Views by hash, math rendering, copy buttons, remembered place.
{
  const views = [...document.querySelectorAll('.view')], jump = document.getElementById('jump'), base = document.title;
  const typeset = el => { if (el.dataset.set || !self.katex) return; el.dataset.set = 1;
    // A display line with several statements separated by \qquad wraps between them on a narrow screen.
    el.querySelectorAll('.mm').forEach(n => { const t = n.textContent; if (t.includes('\\begin') && /\\begin(?:(?!\\end)[\s\S])*\\qquad/.test(t)) return; const parts = t.split(/\\qquad/).filter(x => x.trim()); if (parts.length < 2) return; n.className = 'row'; n.replaceChildren(...parts.map(x => { const d = document.createElement('div'); d.className = 'mm'; d.textContent = x; return d; })); });
    el.querySelectorAll('.m,.mm').forEach(n => { const t = n.textContent; try { katex.render(t, n, { displayMode: n.className === 'mm', throwOnError: true, strict: false }); } catch (e) { n.textContent = t; n.classList.add('raw'); console.error('TeX', t, e.message); } }); };
  const show = () => { const id = location.hash.slice(1), v = views.find(x => x.id === id) || views[0];
    views.forEach(x => { x.hidden = x !== v; }); typeset(v); document.title = v.dataset.title ? v.dataset.title : base; scrollTo(0, 0);
    jump.querySelectorAll('a').forEach(a => { const on = a.getAttribute('href') === '#' + v.id; if (on) { a.setAttribute('aria-current', 'page'); jump.scrollLeft = a.offsetLeft - jump.clientWidth / 2; } else a.removeAttribute('aria-current'); });
    if (/^l\d+$/.test(v.id)) try { localStorage.setItem('rbd-last', v.id); } catch (e) { /* private mode */ } };
  try { const l = localStorage.getItem('rbd-last'), a = document.getElementById('resume'); if (/^l\d+$/.test(l || '') && l !== 'l1') { a.href = '#' + l; a.textContent = 'Continue with lecture ' + l.slice(1); } } catch (e) { /* private mode */ }
  document.addEventListener('click', e => { const b = e.target.closest('.copy'); if (!b) return; const t = b.closest('.code').querySelector('pre').textContent;
    navigator.clipboard.writeText(t).then(() => { b.textContent = 'Copied'; }, () => { b.textContent = 'Press and hold to copy'; }); setTimeout(() => { b.textContent = 'Copy'; }, 1800); });
  addEventListener('hashchange', show); show();
}
