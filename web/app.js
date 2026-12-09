const byId = id => document.getElementById(id);
const number = new Intl.NumberFormat('en-GB');
const dateFormat = new Intl.DateTimeFormat('en-GB', {day: 'numeric', month: 'short', year: 'numeric', timeZone: 'UTC'});
const filters = byId('filters');
const recordDialog = byId('record-dialog');
const recordForm = byId('record-form');
const state = {page: 1, dataset: null, version: 0, recordRequest: 0, appliedFilters: new URLSearchParams()};

async function response(url, options) {
  const result = await fetch(url, options);
  if (!result.ok) {
    const detail = await result.json().catch(() => ({}));
    throw new Error(detail.error || `Request failed (${result.status}).`);
  }
  return result;
}

async function api(url, options) {
  return (await response(url, options)).json();
}

function notify(message, isError = false) {
  const notice = byId('notice');
  notice.textContent = message;
  notice.classList.toggle('error', isError);
  notice.hidden = !message;
}

function attachCalendar(field) {
  const picker = document.createElement('input');
  picker.type = 'date';
  if (typeof picker.showPicker !== 'function') return;
  picker.className = 'native-date-picker';
  picker.tabIndex = -1;
  picker.setAttribute('aria-hidden', 'true');
  const trigger = document.createElement('button');
  trigger.type = 'button';
  trigger.className = 'date-calendar';
  trigger.textContent = '▦';
  trigger.setAttribute('aria-label', field.dataset.calendar);
  const container = document.createElement('div');
  container.className = 'date-control';
  field.before(container);
  container.append(field, picker, trigger);

  trigger.addEventListener('click', () => {
    picker.value = field.value;
    try {
      picker.showPicker();
    } catch {
      field.focus();
    }
  });
  picker.addEventListener('change', () => { field.value = picker.value; });
}

function run(action) {
  return Promise.resolve().then(action).catch(error => notify(error.message, true));
}

function table(id, rows, columnCount, actions) {
  const body = byId(id);
  body.replaceChildren();
  if (!rows.length) {
    const empty = body.insertRow().insertCell();
    empty.colSpan = columnCount;
    empty.className = 'empty-cell';
    empty.textContent = 'No matching results.';
    return;
  }
  for (const values of rows) {
    const row = body.insertRow();
    for (const value of values) row.insertCell().textContent = typeof value === 'number' ? number.format(value) : value;
    if (actions) actions(row.insertCell(), values);
  }
}

async function refreshOverview() {
  const {summary, dates, items} = await api('/api/overview');
  state.dataset = summary;
  for (const [label, count] of Object.entries(summary)) byId(`metric-${label}`).textContent = number.format(count);
  const [start, end] = dates;
  byId('date-range').textContent = start
    ? `${dateFormat.format(new Date(`${start}T00:00:00Z`))} – ${dateFormat.format(new Date(`${end}T00:00:00Z`))}` : '';
  byId('dataset-label').textContent = summary.baskets ? 'Dataset loaded' : 'No dataset loaded';
  byId('item-options').replaceChildren(...items.map(item => {
    const option = document.createElement('option');
    option.value = item;
    return option;
  }));
}

function editButtons(cell, values) {
  const wrapper = document.createElement('div');
  wrapper.className = 'row-actions';
  const edit = document.createElement('button');
  edit.type = 'button';
  edit.textContent = 'Edit';
  edit.setAttribute('aria-label', `Edit ${values[2]} for member ${values[0]}`);
  edit.addEventListener('click', () => openRecord(values));
  const remove = document.createElement('button');
  remove.type = 'button';
  remove.className = 'delete';
  remove.textContent = 'Delete';
  remove.setAttribute('aria-label', `Delete ${values[2]} for member ${values[0]}`);
  remove.addEventListener('click', () => run(async () => {
    const [member, date, item] = values;
    if (!window.confirm(`Remove ${item} from member ${member}'s basket on ${date}?`)) return;
    const result = await updateRecord('DELETE', {member, date, item});
    await afterRecordChange(result.message);
  }));
  wrapper.append(edit, remove);
  cell.append(wrapper);
}

async function loadRecords(page = 1, selectedFilters = state.appliedFilters) {
  const requestId = ++state.recordRequest;
  const query = new URLSearchParams(selectedFilters);
  query.set('page', page);
  const result = await api(`/api/records?${query}`);
  if (requestId !== state.recordRequest) return;
  const lastPage = Math.max(1, Math.ceil(result.total / result.page_size));
  if (page > lastPage) return loadRecords(lastPage, selectedFilters);
  state.page = page;
  state.appliedFilters = selectedFilters;
  table('record-rows', result.rows, 5, editButtons);
  byId('record-count').textContent = `${number.format(result.total)} ${result.total === 1 ? 'item line' : 'item lines'}`;
  byId('page-number').textContent = `Page ${page} of ${number.format(lastPage)}`;
  byId('previous').disabled = page === 1;
  byId('next').disabled = page === lastPage;
}

function readFilters() {
  const selected = new URLSearchParams();
  for (const [name, value] of new FormData(filters)) {
    if (value.trim()) selected.set(name, value.trim());
  }
  return selected;
}

function openRecord(values) {
  const [member, date, item, quantity] = values || ['', '', '', 1];
  recordForm.dataset.mode = values ? 'PATCH' : 'POST';
  byId('dialog-title').textContent = values ? 'Edit basket item' : 'Add basket item';
  byId('record-help').textContent = values ? `Update the quantity for ${item}.` : 'If this product is already in the basket, the quantity is added to the existing record.';
  for (const [key, value] of Object.entries({member, date, item, quantity})) {
    const field = recordForm.elements.namedItem(key);
    field.value = value;
    field.readOnly = Boolean(values && key !== 'quantity');
  }
  byId('form-error').hidden = true;
  recordDialog.showModal();
  recordForm.elements.namedItem(values ? 'quantity' : 'member').focus();
}

function updateRecord(method, payload) {
  return api('/api/records', {method, headers: {'Content-Type': 'application/json'}, body: JSON.stringify(payload)});
}

async function afterRecordChange(message) {
  state.version++;
  notify(message);
  await Promise.all([refreshOverview(), loadRecords(state.page)]);
}

async function loadRecommendations() {
  const item = byId('recommend-form').elements.namedItem('item').value.trim();
  const data = await api(`/api/recommendations?${new URLSearchParams({item})}`);
  byId('related-heading').textContent = `Bought with ${item}`;
  table('related-rows', data.related, 2);
  table('pair-rows', data.pairs, 3);
}

async function loadReports() {
  const member = byId('member-form').elements.namedItem('member').value.trim();
  const data = await api(`/api/reports?${new URLSearchParams({member})}`);
  for (const [key, rows] of Object.entries(data)) table(`${key}-rows`, rows, key === 'members' ? 3 : 2);
  const showCharts = Boolean(state.dataset?.item_records);
  byId('charts').hidden = !showCharts;
  byId('chart-message').hidden = showCharts;
  if (showCharts) {
    for (const image of document.querySelectorAll('[data-chart]')) {
      const path = `/api/chart/${image.dataset.chart}?v=${state.version}`;
      if (image.getAttribute('src') !== path) image.src = path;
      image.closest('a').href = path;
    }
  }
}

async function downloadCsv(query = new URLSearchParams()) {
  const result = await response(`/api/export?${query}`);
  const filename = result.headers.get('Content-Disposition')?.match(/filename="?([^";]+)/i)?.[1] || 'basket_items.csv';
  const link = document.createElement('a');
  link.href = URL.createObjectURL(await result.blob());
  link.download = filename;
  document.body.append(link);
  link.click();
  link.remove();
  setTimeout(() => URL.revokeObjectURL(link.href), 1000);
  notify(`Downloaded ${filename}.`);
}

const pages = [...document.querySelectorAll('[data-page]')];

async function route() {
  const target = location.hash.slice(1);
  const page = pages.find(element => element.dataset.page === target) || pages[0];
  pages.forEach(element => { element.hidden = element !== page; });
  document.querySelectorAll('nav a').forEach(link => {
    if (link.hash.slice(1) === page.dataset.page) link.setAttribute('aria-current', 'page');
    else link.removeAttribute('aria-current');
  });
  notify('');
  if (page.dataset.page === 'transactions') await loadRecords(state.page);
  if (page.dataset.page === 'recommendations') await loadRecommendations();
  if (page.dataset.page === 'reports') await loadReports();
}

filters.addEventListener('submit', event => {
  event.preventDefault();
  notify('');
  run(() => loadRecords(1, readFilters()));
});
filters.addEventListener('reset', () => {
  notify('');
  run(() => loadRecords(1, new URLSearchParams()));
});
byId('site-search').addEventListener('submit', event => {
  event.preventDefault();
  const item = byId('site-item').value.trim();
  if (!item) return;
  filters.querySelectorAll('input').forEach(input => { input.value = ''; });
  filters.elements.namedItem('item').value = item;
  state.appliedFilters = readFilters();
  state.page = 1;
  if (location.hash === '#transactions') {
    notify('');
    run(() => loadRecords());
  }
  else location.hash = 'transactions';
});
byId('previous').addEventListener('click', () => run(() => loadRecords(state.page - 1)));
byId('next').addEventListener('click', () => run(() => loadRecords(state.page + 1)));
byId('add-record').addEventListener('click', () => openRecord());
byId('cancel-record').addEventListener('click', () => recordDialog.close());
recordForm.addEventListener('submit', async event => {
  event.preventDefault();
  const errorOutput = byId('form-error');
  errorOutput.hidden = true;
  const submit = recordForm.querySelector('[type="submit"]');
  submit.disabled = true;
  try {
    const payload = Object.fromEntries(new FormData(recordForm));
    payload.quantity = Number(payload.quantity);
    const result = await updateRecord(recordForm.dataset.mode, payload);
    recordDialog.close();
    await run(() => afterRecordChange(result.message));
  } catch (error) {
    errorOutput.textContent = error.message;
    errorOutput.hidden = false;
  } finally {
    submit.disabled = false;
  }
});
byId('recommend-form').addEventListener('submit', event => {
  event.preventDefault();
  run(loadRecommendations);
});
byId('member-form').addEventListener('submit', event => {
  event.preventDefault();
  run(loadReports);
});
byId('export-filtered').addEventListener('click', () => run(() => downloadCsv(state.appliedFilters)));
byId('export-all').addEventListener('click', () => run(() => downloadCsv()));
byId('import-form').addEventListener('submit', event => {
  event.preventDefault();
  const form = event.currentTarget;
  const submit = form.querySelector('[type="submit"]');
  submit.disabled = true;
  run(async () => {
    const result = await api('/api/import', {method: 'POST', body: new FormData(form)});
    state.version++;
    form.reset();
    notify(result.message);
    await refreshOverview();
  }).finally(() => { submit.disabled = false; });
});
window.addEventListener('hashchange', () => run(route));
document.querySelectorAll('[data-calendar]').forEach(attachCalendar);
document.querySelector('.skip').addEventListener('click', event => {
  event.preventDefault();
  byId('workspace').focus();
});
run(async () => {
  await refreshOverview();
  await route();
});
