// Buscador de /library/: sugiere librerías mientras se escribe y abre la ficha elegida.
// Patrón combobox con lista (ARIA): el foco queda en el campo y aria-activedescendant marca la
// opción. Los datos salen de las filas de la tabla de la misma página: nada inline ni pedidos extra.
(() => {
  'use strict';
  const LIMIT = 8;
  const normalize = (text) =>
    text.trim().toLowerCase().replace(/[-_.\s]+/g, '-').replace(/^-+|-+$/g, '');

  // Exacta primero, después las que empiezan con el texto y después las que lo contienen;
  // dentro de cada grupo, el orden de la página (por descargas).
  const rank = (entries, query, limit = LIMIT) => {
    const q = normalize(query);
    if (!q) return [];
    const exact = [];
    const start = [];
    const inside = [];
    for (const entry of entries) {
      if (entry.key === q) exact.push(entry);
      else if (entry.key.startsWith(q)) start.push(entry);
      else if (entry.key.includes(q)) inside.push(entry);
    }
    return [...exact, ...start, ...inside].slice(0, limit);
  };

  if (typeof module === 'object' && module.exports) {
    module.exports = { rank, normalize };
  }
  if (typeof document === 'undefined') return;

  const panel = document.getElementById('finder');
  if (!panel) return;
  const form = document.getElementById('finder-form');
  const input = document.getElementById('finder-q');
  const list = document.getElementById('finder-list');
  const status = document.getElementById('finder-status');

  const entries = [...document.querySelectorAll('tr[data-name]')].map((row) => {
    const link = row.querySelector('a.package');
    const category = row.querySelector('td.category');
    const swatch = category && category.querySelector('.sw');
    return {
      key: row.dataset.name,
      name: link.textContent,
      href: link.getAttribute('href'),
      category: category ? category.textContent.trim() : '',
      domain: swatch ? [...swatch.classList].find((c) => c.startsWith('d-')) : '',
    };
  });

  let found = [];
  let active = -1;
  let announce = 0;

  const say = (text) => {
    clearTimeout(announce);
    // Espera a que se deje de escribir para no repetir el aviso en cada tecla.
    announce = setTimeout(() => {
      status.textContent = text;
    }, 400);
  };

  const close = () => {
    list.hidden = true;
    input.setAttribute('aria-expanded', 'false');
    input.removeAttribute('aria-activedescendant');
    active = -1;
  };

  const highlight = (index) => {
    active = index;
    [...list.children].forEach((option, i) => {
      option.setAttribute('aria-selected', String(i === index));
    });
    if (index < 0) {
      input.removeAttribute('aria-activedescendant');
      return;
    }
    const option = list.children[index];
    input.setAttribute('aria-activedescendant', option.id);
    option.scrollIntoView({ block: 'nearest' });
  };

  const option = (entry, index) => {
    const item = document.createElement('li');
    item.id = `finder-option-${index}`;
    item.setAttribute('role', 'option');
    item.setAttribute('aria-selected', 'false');
    const name = document.createElement('span');
    name.className = 'package';
    name.textContent = entry.name;
    const category = document.createElement('span');
    category.className = 'category';
    const swatch = document.createElement('i');
    swatch.className = `sw ${entry.domain}`.trim();
    category.append(swatch, ' ', entry.category);
    item.append(name, category);
    item.addEventListener('pointerdown', (event) => event.preventDefault());
    item.addEventListener('click', () => go(entry));
    return item;
  };

  const update = () => {
    found = rank(entries, input.value);
    list.replaceChildren(...found.map(option));
    const query = input.value.trim();
    if (!query) {
      close();
      say('');
      return;
    }
    if (found.length) {
      list.hidden = false;
      input.setAttribute('aria-expanded', 'true');
      highlight(-1);
      const template = found.length === 1 ? status.dataset.one : status.dataset.many;
      say(template.replace('{n}', found.length));
    } else {
      close();
      say(status.dataset.none.replace('{q}', query).replace('{total}', status.dataset.total));
    }
  };

  const go = (entry) => {
    close();
    location.assign(entry.href);
  };

  input.addEventListener('input', update);
  input.addEventListener('keydown', (event) => {
    if (event.key === 'ArrowDown' || event.key === 'ArrowUp') {
      event.preventDefault();
      if (list.hidden) {
        update();
        if (!found.length) return;
      }
      const step = event.key === 'ArrowDown' ? 1 : -1;
      const next = active + step;
      highlight(next < 0 ? found.length - 1 : next >= found.length ? 0 : next);
    } else if (event.key === 'Escape') {
      if (!list.hidden) {
        event.preventDefault();
        close();
      } else if (input.value) {
        event.preventDefault();
        input.value = '';
        update();
      }
    } else if (event.key === 'Enter') {
      event.preventDefault();
      // Con un método de entrada (IME), Enter confirma la palabra: no se navega todavía.
      if (event.isComposing || event.keyCode === 229) return;
      form.requestSubmit();
    }
  });
  input.addEventListener('blur', close);
  input.addEventListener('focus', () => {
    if (input.value.trim()) update();
  });

  // Enter o el botón: la opción marcada o, si no hay, la primera sugerencia.
  form.addEventListener('submit', (event) => {
    event.preventDefault();
    if (!found.length) found = rank(entries, input.value);
    const entry = found[active] || found[0];
    if (entry) go(entry);
    else update();
  });

  panel.hidden = false;
})();
