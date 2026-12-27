const form = document.getElementById('search');
const results = document.getElementById('results');
const stop = new Set('a an and are as at be by do does for from how in is it of on or the to what when which with'.split(' '));
const words = s => (s.toLowerCase().match(/[a-z0-9]+/g) || []).filter(w => !stop.has(w));
let index;
function element(tag, text) {
  const el = document.createElement(tag);
  el.textContent = text;
  return el;
}
async function loadIndex() {
  if (index) return index;
  const response = await fetch('/search-index.json');
  if (!response.ok) throw new Error('Search index unavailable.');
  const rows = await response.json();
  const frequency = new Map();
  const docs = rows.map(row => {
    const tokens = words(row.title + ' ' + row.chapter + ' ' + row.section + ' ' + row.text);
    const counts = new Map();
    tokens.forEach(t => counts.set(t, (counts.get(t) || 0) + 1));
    counts.forEach((_, t) => frequency.set(t, (frequency.get(t) || 0) + 1));
    return {row, counts, length: tokens.length};
  });
  index = {docs, frequency, average: docs.reduce((s, d) => s + d.length, 0) / docs.length};
  return index;
}
form.addEventListener('submit', async event => {
  event.preventDefault();
  const button = document.getElementById('submit');
  button.disabled = true;
  results.replaceChildren(element('p', 'Loading passages…'));
  try {
    const {docs, frequency, average} = await loadIndex();
    const entity = document.getElementById('entity').value;
    const terms = [...new Set(words(document.getElementById('q').value))];
    const ranked = docs.filter(d => d.row.entity_type === entity).map(d => {
      let score = 0;
      for (const term of terms) {
        const tf = d.counts.get(term) || 0;
        const df = frequency.get(term) || 0;
        if (tf) score += Math.log(1 + (docs.length - df + .5) / (df + .5)) *
          tf * 2.2 / (tf + 1.2 * (.25 + .75 * d.length / average));
      }
      return {row: d.row, score};
    }).filter(d => d.score > 0).sort((a, b) => b.score - a.score).slice(0, 5);
    results.replaceChildren();
    if (!ranked.length) {
      results.append(element('p', 'No matching passages found. Try a more specific RBI digital lending term.'));
      return;
    }
    results.append(element('h2', 'Matching source passages'));
    for (const {row} of ranked) {
      const card = document.createElement('article');
      card.append(element('h3', 'Paragraph ' + row.paragraph), element('small', row.title),
        element('p', row.text));
      const link = element('a', 'Open official RBI direction ↗');
      const url = new URL(row.url);
      if (url.protocol === 'https:' && url.hostname === 'www.rbi.org.in') link.href = url.href;
      link.target = '_blank'; link.rel = 'noopener noreferrer';
      card.append(link); results.append(card);
    }
  } catch (error) {
    results.replaceChildren(element('p', error.message || 'Search unavailable.'));
  } finally { button.disabled = false; }
});
