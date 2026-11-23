const guide = document.querySelector('[data-strategy-guide]');
const search = guide.querySelector('[data-guide-search]');
const input = search.querySelector('input');
const status = search.querySelector('[data-guide-status]');
const sections = Array.from(guide.querySelectorAll('[data-guide-section]'), section => ({
  section,
  entries: Array.from(section.querySelectorAll('[data-guide-entry]'), entry => ({
    entry, text: entry.textContent.toLowerCase().replace(/\s+/g, ' ')
  }))
}));

function filterEntries() {
  const words = input.value.toLowerCase().trim().split(/\s+/).filter(Boolean);
  let matches = 0;
  for (const {section, entries} of sections) {
    let sectionMatches = 0;
    for (const {entry, text} of entries) {
      entry.hidden = !words.every(word => text.includes(word));
      if (!entry.hidden) sectionMatches++;
    }
    section.hidden = sectionMatches === 0;
    matches += sectionMatches;
  }
  status.textContent = words.length === 0 ? '' : matches === 0 ? 'No matches. Try a different name or ability.' :
    `${matches} ${matches === 1 ? 'entry' : 'entries'} found.`;
}

function openLinkedEntry() {
  const entry = document.getElementById(location.hash.slice(1));
  if (!entry?.matches('[data-guide-entry]')) return;
  if (entry.hidden) {
    input.value = '';
    filterEntries();
  }
  entry.open = true;
  entry.scrollIntoView({block: 'start'});
}

input.addEventListener('input', filterEntries);
window.addEventListener('hashchange', openLinkedEntry);
guide.addEventListener('click', event => {
  const link = event.target.closest('a[href^="#"]');
  if (link?.hash === location.hash) openLinkedEntry();
});
search.hidden = false;
openLinkedEntry();
