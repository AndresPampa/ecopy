// Buscador y filtro del catálogo: el texto busca en el nombre (sin distinguir -, _ ni .) y los tags
// se combinan con AND; todo queda en la URL (?q=…&tag=…).
(() => {
  'use strict';
  const panel = document.getElementById('filters');
  const form = document.getElementById('filter-form');
  const search = document.getElementById('q');
  const count = document.getElementById('filter-count');
  const rows = [...document.querySelectorAll('tr[data-tags]')];
  const buttons = [...panel.querySelectorAll('[data-tag]')];
  const known = new Set(buttons.map((b) => b.dataset.tag));
  const params = new URLSearchParams(location.search);
  const active = new Set(params.getAll('tag').filter((t) => known.has(t)));
  const normalize = (text) => text.trim().toLowerCase().replace(/[-_.\s]+/g, '-');
  search.value = params.get('q') || '';

  const apply = () => {
    const query = normalize(search.value);
    let shown = 0;
    rows.forEach((row) => {
      const tags = new Set(row.dataset.tags.split(' '));
      const visible =
        [...active].every((tag) => tags.has(tag)) && (!query || row.dataset.name.includes(query));
      row.hidden = !visible;
      shown += visible ? 1 : 0;
    });
    buttons.forEach((b) => b.setAttribute('aria-pressed', String(active.has(b.dataset.tag))));
    count.textContent = count.dataset.template.replace('{shown}', shown).replace('{total}', rows.length);
    const state = new URLSearchParams([...active].map((tag) => ['tag', tag]));
    if (search.value.trim()) state.set('q', search.value.trim());
    const url = state.toString();
    history.replaceState(null, '', (url ? `?${url}` : location.pathname) + location.hash);
  };

  buttons.forEach((button) =>
    button.addEventListener('click', () => {
      const tag = button.dataset.tag;
      if (active.has(tag)) active.delete(tag);
      else active.add(tag);
      apply();
    })
  );
  search.addEventListener('input', apply);
  // Enter no recarga la página: el filtro ya se aplicó al escribir.
  form.addEventListener('submit', (event) => event.preventDefault());
  panel.hidden = false;
  apply();
})();
