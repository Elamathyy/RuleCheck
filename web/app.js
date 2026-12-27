const paths = {
  chat: '<path d="M4 5h16v11H9l-5 4z"/>',
  book: '<path d="M4 5c4-2 6-2 8 0 2-2 4-2 8 0v13c-4-2-6-2-8 0-2-2-4-2-8 0zM12 5v13"/>',
  shield: '<path d="M12 3l8 3v6c0 5-4 8-8 10-4-2-8-5-8-10V6zM8 12l3 3 5-6"/>',
  spark: '<path d="M12 2l2.2 7.8L22 12l-7.8 2.2L12 22l-2.2-7.8L2 12l7.8-2.2z"/>',
  clock: '<circle cx="12" cy="12" r="9"/><path d="M12 7v5l3 2"/>',
  file: '<path d="M6 3h9l4 4v14H6zM14 3v5h5M9 12h7M9 16h7"/>',
  lock: '<rect x="5" y="10" width="14" height="11" rx="2"/><path d="M8 10V7a4 4 0 018 0v3"/>',
  send: '<path d="M3 11l18-8-8 18-2-8zM11 13L21 3"/>'
};
function icon(name) {
  const el = document.createElementNS('http://www.w3.org/2000/svg', 'svg');
  el.setAttribute('viewBox', '0 0 24 24');
  el.setAttribute('aria-hidden', 'true');
  el.innerHTML = paths[name] || paths.file;
  return el;
}
document.querySelectorAll('[data-icon]').forEach(el => el.append(icon(el.dataset.icon)));
const $ = id => document.getElementById(id);
function node(tag, cls, text) {
  const el = document.createElement(tag);
  if (cls) el.className = cls;
  if (text !== undefined) el.textContent = text;
  return el;
}
const topics = [
  ['Cooling-off period', 'What is the cooling-off period for digital loans?', 'clock'],
  ['Key Facts Statement', 'What information must a Key Facts Statement include?', 'file'],
  ['Borrower data privacy', 'What are the requirements for collecting borrowers’ personal data in digital lending?', 'lock'],
  ['Grievance redressal', 'What grievance redressal requirements apply to digital lending?', 'shield']
];
let docs = [], busy = false;
function page(name) {
  $('research').hidden = name !== 'research';
  $('library').hidden = name !== 'library';
  $('crumb-page').textContent = name === 'research' ? 'Research assistant' : 'Document library';
  document.querySelectorAll('.nav').forEach(b => b.classList.toggle('active', b.dataset.page === name));
  $('sidebar').classList.remove('open');
}
document.querySelectorAll('.nav').forEach(b => b.onclick = () => page(b.dataset.page));
$('menu').onclick = () => $('sidebar').classList.toggle('open');
topics.forEach(([title, question, symbol]) => {
  const b = node('button', 'suggestion'); b.type = 'button';
  const tile = node('span', 'tile-icon'); tile.append(icon(symbol));
  const copy = node('span'); copy.append(node('strong', '', title), node('small', '', question));
  b.append(tile, copy); b.onclick = () => ask(question);
  $('suggestions').append(b);
});
function safeLink(url, label) {
  const a = node('a', '', label);
  try {
    const u = new URL(url);
    if (u.protocol === 'https:' && ['rbi.org.in', 'www.rbi.org.in'].includes(u.hostname)) {
      a.href = u.href; a.target = '_blank'; a.rel = 'noopener noreferrer';
    }
  } catch (_) {}
  return a;
}
function renderLibrary() {
  const q = $('filter').value.toLowerCase().trim();
  $('documents').replaceChildren();
  const filtered = docs.filter(d => (d.title + ' ' + d.date).toLowerCase().includes(q));
  if (!filtered.length) $('documents').append(node('p', 'muted', 'No matching documents.'));
  filtered.forEach(d => {
    const card = node('article', 'doc');
    card.append(node('span', 'badge ' + (d.status === 'replaced' ? 'replaced' : ''), d.status),
      node('h3', '', d.title), node('p', '', d.date), safeLink(d.url, 'Open RBI source ↗'));
    $('documents').append(card);
  });
}
$('filter').oninput = renderLibrary;
function addHistory(q) {
  if ($('history').querySelector('p')) $('history').replaceChildren();
  const b = node('button', '', q); b.title = q;
  b.onclick = () => { page('research'); $('question').value = q; $('question').focus(); };
  $('history').prepend(b);
}
function showAnswer(turn, result) {
  const card = node('article', 'answer-card');
  const head = node('div', 'answer-head');
  head.append(node('strong', '', 'RuleCheck answer'));
  const copy = node('button', 'copy', 'Copy'); copy.type = 'button';
  copy.onclick = async () => {
    try { await navigator.clipboard.writeText(result.answer); copy.textContent = 'Copied'; }
    catch (_) { copy.textContent = 'Copy unavailable'; }
  };
  head.append(copy);
  card.append(head, node('p', 'answer-text', result.answer));
  (result.warnings || []).forEach(w => card.append(node('p', 'warning', w)));
  if (result.sources?.length) {
    const evidence = node('section', 'evidence');
    evidence.append(node('h3', '', 'Source evidence · ' + result.sources.length));
    result.sources.forEach((s, i) => {
      const detail = node('details', 'source');
      detail.append(node('summary', '', '[' + (i + 1) + '] ' + s.title + ' · ¶ ' + s.paragraph),
        node('p', 'muted', s.date + ' · ' + s.status), node('p', '', s.text),
        safeLink(s.url, 'Open official RBI document ↗'));
      (result.evidence || []).filter(e => e.source_position === i + 1).forEach(e => {
        detail.append(node('blockquote', '', '“' + e.quote + '”'));
      });
      evidence.append(detail);
    });
    card.append(evidence);
  }
  if (typeof result.elapsed_seconds === 'number')
    card.append(node('p', 'muted', 'Local response · ' + result.elapsed_seconds + ' s'));
  turn.append(card);
}
async function ask(q) {
  q = q.trim();
  if (busy || q.length < 3) return;
  if (!$('entity').value) {
    page('research');
    $('question').value = q;
    $('entity').focus();
    $('entity').setCustomValidity('Select the regulated entity first.');
    $('entity').reportValidity();
    return;
  }
  busy = true; page('research'); $('submit').disabled = true;
  $('welcome').hidden = true; $('conversation').hidden = false;
  $('question').value = ''; addHistory(q);
  const turn = node('div', 'turn');
  turn.append(node('div', 'question-bubble', q));
  const load = node('div', 'loading');
  load.append(node('span', 'spinner'), node('span', '', 'Searching RBI documents and preparing a local answer…'));
  turn.append(load); $('conversation').append(turn);
  turn.scrollIntoView({behavior: 'smooth', block: 'nearest'});
  try {
    const response = await fetch('/ask/stream', {method: 'POST', headers: {'Content-Type': 'application/json'}, body: JSON.stringify({question: q, entity_type: $('entity').value})});
    if (!response.ok) {
      const error = await response.json();
      throw new Error(typeof error.detail === 'string' ? error.detail : 'Request failed.');
    }
    const reader = response.body.getReader(), decoder = new TextDecoder();
    let pending = '', result, preview;
    while (true) {
      const {value, done} = await reader.read();
      if (done) break;
      pending += decoder.decode(value, {stream: true});
      const events = pending.split('\n\n'); pending = events.pop();
      for (const event of events) {
        if (!event.startsWith('data: ')) continue;
        const message = JSON.parse(event.slice(6));
        if (message.type === 'error') throw new Error(message.data);
        if (message.type === 'text') {
          if (!preview) { load.remove(); preview = node('p', 'answer-text'); turn.append(preview); }
          preview.textContent += message.data;
        }
        if (message.type === 'result') result = message.data;
      }
    }
    if (!result) throw new Error('The local response was interrupted.');
    load.remove(); preview?.remove(); showAnswer(turn, result);
  } catch (e) {
    load.remove(); turn.append(node('p', 'warning', e.message || 'Local services are unavailable.'));
    $('question').value = q;
  } finally { busy = false; $('submit').disabled = false; }
}
$('entity').onchange = () => $('entity').setCustomValidity('');
$('ask-form').onsubmit = e => { e.preventDefault(); ask($('question').value); };
$('question').onkeydown = e => { if ((e.ctrlKey || e.metaKey) && e.key === 'Enter') { e.preventDefault(); ask(e.target.value); } };
fetch('/library').then(r => r.json()).then(data => {
  docs = data.documents; $('doc-count').textContent = docs.length; renderLibrary();
}).catch(() => { $('doc-count').textContent = '?'; });
fetch('/status').then(r => r.json()).then(data => {
  $('status').className = 'status ' + (data.ready ? 'ready' : 'off');
  $('status').querySelector('span').textContent = data.ready ? 'Local services ready' : 'Setup required';
  $('status').title = Object.entries(data.checks).map(([k,v]) => k + ': ' + (v ? 'ready' : 'unavailable')).join(', ');
}).catch(() => { $('status').className = 'status off'; $('status').querySelector('span').textContent = 'Service unavailable'; });
