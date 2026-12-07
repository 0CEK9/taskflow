const api = '/api/v1';
const state = { tasks: [], categories: [], view: 'all', tab: 'open', categoryId: null, sort: 'due', query: '', status: '', priority: '', dueBefore: '', authHeader: null };
const $ = (selector) => document.querySelector(selector);
const escapeHtml = (value = '') => String(value).replace(/[&<>"']/g, ch => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' }[ch]));

async function request(path, options = {}) {
  const response = await fetch(`${api}${path}`, { ...options, headers: { 'Content-Type': 'application/json', ...(state.authHeader ? { Authorization: state.authHeader } : {}), ...(options.headers || {}) } });
  if (response.status === 204) return null;
  const body = await response.json().catch(() => ({}));
  if (!response.ok) {
    if (response.status === 401) { showLogin(); const error = new Error('Sign in to continue'); error.status = 401; throw error; }
    const details = body.fieldErrors ? Object.values(body.fieldErrors).join('. ') : body.message;
    throw new Error(details || `Request failed (${response.status})`);
  }
  return body;
}

async function loadData() {
  try {
    const [categories, tasks] = await Promise.all([request('/categories'), request('/tasks')]);
    state.categories = categories;
    state.tasks = tasks;
    $('#connection-label').textContent = 'Connected to TaskFlow API';
    render();
  } catch (error) {
    $('#connection-label').textContent = 'Could not reach the TaskFlow API';
    document.querySelector('.connection-dot').classList.add('offline');
    $('#result-count').textContent = 'Please refresh once the API is available';
    $('#empty-state').hidden = false;
    $('#task-list').innerHTML = '';
    if (error.status !== 401) toast(error.message || 'The API is unavailable');
  }
}

function renderCategories() {
  const counts = new Map();
  for (const task of state.tasks) counts.set(task.categoryId, (counts.get(task.categoryId) || 0) + 1);
  $('#category-list').innerHTML = state.categories.map(category => `
    <button class="category-item ${state.categoryId === category.id ? 'active' : ''}" data-category="${category.id}">
      <i class="cat-dot" style="--cat-color:${escapeHtml(category.color)}"></i><span>${escapeHtml(category.name)}</span><span class="cat-count">${counts.get(category.id) || 0}</span>
    </button>`).join('');
  $('#task-category').innerHTML = state.categories.map(category => `<option value="${category.id}">${escapeHtml(category.name)}</option>`).join('');
}

function visibleTasks() {
  let items = [...state.tasks];
  if (state.view === 'today') {
    const today = new Date().toISOString().slice(0, 10);
    items = items.filter(task => task.dueDate === today && task.status !== 'DONE');
  }
  if (state.view === 'completed') items = items.filter(task => task.status === 'DONE');
  if (state.tab === 'open' && state.view !== 'completed') items = items.filter(task => task.status !== 'DONE');
  if (state.tab === 'done') items = items.filter(task => task.status === 'DONE');
  if (state.categoryId) items = items.filter(task => task.categoryId === Number(state.categoryId));
  if (state.status) items = items.filter(task => task.status === state.status);
  if (state.priority) items = items.filter(task => task.priority === state.priority);
  if (state.dueBefore) items = items.filter(task => task.dueDate && task.dueDate <= state.dueBefore);
  if (state.query) {
    const q = state.query.toLowerCase();
    items = items.filter(task => `${task.title} ${task.description || ''} ${task.categoryName}`.toLowerCase().includes(q));
  }
  const rank = { TODO: 0, IN_PROGRESS: 1, DONE: 2 };
  items.sort((a, b) => {
    if (state.sort === 'priority') {
      const priority = { HIGH: 0, MEDIUM: 1, LOW: 2 };
      return priority[a.priority] - priority[b.priority] || rank[a.status] - rank[b.status];
    }
    if (state.sort === 'newest') return new Date(b.createdAt) - new Date(a.createdAt);
    const due = (a.dueDate || '9999-12-31').localeCompare(b.dueDate || '9999-12-31');
    return due || rank[a.status] - rank[b.status];
  });
  return items;
}

function render() {
  renderCategories();
  const open = state.tasks.filter(task => task.status !== 'DONE');
  const done = state.tasks.filter(task => task.status === 'DONE');
  const today = new Date();
  const week = new Date(today); week.setDate(today.getDate() + 7);
  const due = open.filter(task => task.dueDate && new Date(`${task.dueDate}T00:00:00`) <= week).length;
  $('#open-total').textContent = open.length;
  $('#due-total').textContent = due;
  $('#done-total').textContent = done.length;
  $('#all-count').textContent = open.length;
  $('#today-count').textContent = open.filter(task => task.dueDate === today.toISOString().slice(0, 10)).length;
  $('#open-tab-count').textContent = open.length;
  $('#done-tab-count').textContent = done.length;
  $('#current-weekday').textContent = new Intl.DateTimeFormat('en', { weekday: 'long' }).format(today).toUpperCase();
  $('#current-date').textContent = new Intl.DateTimeFormat('en', { month: 'long', day: 'numeric' }).format(today).toUpperCase();
  $('#list-title').textContent = state.categoryId ? (state.categories.find(c => c.id === Number(state.categoryId))?.name || 'Project tasks') : (state.view === 'today' ? 'Due today' : state.view === 'completed' ? 'Completed tasks' : 'My tasks');

  const tasks = visibleTasks();
  $('#result-count').textContent = `${tasks.length} ${tasks.length === 1 ? 'task' : 'tasks'}`;
  $('#task-list').innerHTML = tasks.map(taskRow).join('');
  $('#empty-state').hidden = tasks.length > 0;
  $('#filter-count').textContent = [state.status, state.priority, state.dueBefore].filter(Boolean).length || '';
  document.querySelectorAll('.nav-link').forEach(item => item.classList.toggle('active', item.dataset.view === state.view));
  document.querySelectorAll('.tab').forEach(item => item.classList.toggle('active', item.dataset.tab === state.tab));
}

function taskRow(task) {
  const due = task.dueDate ? new Date(`${task.dueDate}T00:00:00`) : null;
  const today = new Date(); today.setHours(0, 0, 0, 0);
  const dueClass = due && due < today && task.status !== 'DONE' ? 'overdue' : due && (due - today) / 86400000 <= 2 && task.status !== 'DONE' ? 'soon' : '';
  const dueLabel = due ? new Intl.DateTimeFormat('en', { month: 'short', day: 'numeric' }).format(due) : 'No date';
  const statusLabel = { TODO: 'To do', IN_PROGRESS: 'In progress', DONE: 'Done' }[task.status];
  const priorityLabel = task.priority[0] + task.priority.slice(1).toLowerCase();
  return `<div class="task-row" role="row" data-id="${task.id}">
    <div class="task-main task-col-name"><button class="task-check ${task.status === 'DONE' ? 'done' : ''}" data-action="toggle" aria-label="${task.status === 'DONE' ? 'Reopen' : 'Complete'} ${escapeHtml(task.title)}">${task.status === 'DONE' ? '✓' : ''}</button><div class="task-copy"><div class="task-title" data-action="edit">${escapeHtml(task.title)}</div><div class="task-description">${escapeHtml(task.description || task.categoryName)}</div></div></div>
    <div class="task-col-status"><select class="status-select status-${task.status}" data-action="status" aria-label="Status for ${escapeHtml(task.title)}"><option value="TODO" ${task.status === 'TODO' ? 'selected' : ''}>To do</option><option value="IN_PROGRESS" ${task.status === 'IN_PROGRESS' ? 'selected' : ''}>In progress</option><option value="DONE" ${task.status === 'DONE' ? 'selected' : ''}>Done</option></select></div>
    <div class="task-col-priority"><span class="priority priority-${task.priority}"><i></i>${priorityLabel}</span></div>
    <div class="task-col-date due-date ${dueClass}">${dueLabel}</div>
    <button class="row-menu task-col-menu" data-action="menu" aria-label="Task actions">···</button>
  </div>`;
}

function openDialog(task = null) {
  $('#task-form').reset();
  $('#form-error').hidden = true;
  $('#task-id').value = task?.id || '';
  $('#dialog-title').textContent = task ? 'Edit task' : 'Add a task';
  if (task) {
    $('#task-title').value = task.title;
    $('#task-description').value = task.description || '';
    $('#task-category').value = task.categoryId;
    $('#task-status').value = task.status;
    $('#task-priority').value = task.priority;
    $('#task-date').value = task.dueDate || '';
  } else {
    const next = state.tasks.find(item => item.status !== 'DONE');
    $('#task-category').value = next?.categoryId || state.categories[0]?.id || '';
  }
  $('#task-dialog').showModal();
  $('#task-title').focus();
}

async function saveTask(event) {
  event.preventDefault();
  const id = $('#task-id').value;
  const payload = {
    title: $('#task-title').value.trim(), description: $('#task-description').value.trim(),
    categoryId: Number($('#task-category').value), status: $('#task-status').value,
    priority: $('#task-priority').value, dueDate: $('#task-date').value || null
  };
  try {
    const task = await request(id ? `/tasks/${id}` : '/tasks', { method: id ? 'PUT' : 'POST', body: JSON.stringify(payload) });
    if (id) state.tasks = state.tasks.map(item => item.id === task.id ? task : item); else state.tasks.unshift(task);
    $('#task-dialog').close(); render(); toast(id ? 'Task updated' : 'Task created');
  } catch (error) { $('#form-error').textContent = error.message; $('#form-error').hidden = false; }
}

async function updateTask(task, patch) {
  const payload = { title: task.title, description: task.description || '', categoryId: task.categoryId, status: task.status, priority: task.priority, dueDate: task.dueDate, ...patch };
  try {
    const saved = await request(`/tasks/${task.id}`, { method: 'PUT', body: JSON.stringify(payload) });
    state.tasks = state.tasks.map(item => item.id === saved.id ? saved : item); render();
  } catch (error) { toast(error.message); }
}

function toast(message) {
  const el = $('#toast'); el.textContent = message; el.classList.add('show');
  clearTimeout(toast.timer); toast.timer = setTimeout(() => el.classList.remove('show'), 2300);
}

function showLogin() {
  const dialog = $('#auth-dialog');
  if (!dialog.open) dialog.showModal();
  $('#login-email').focus();
}

function basicHeader(email, password) {
  const bytes = new TextEncoder().encode(`${email.trim()}:${password}`);
  const binary = Array.from(bytes, value => String.fromCharCode(value)).join('');
  return `Basic ${btoa(binary)}`;
}

$('#add-task').addEventListener('click', () => openDialog());
$('#empty-add').addEventListener('click', () => openDialog());
$('#close-dialog').addEventListener('click', () => $('#task-dialog').close());
$('#cancel-dialog').addEventListener('click', () => $('#task-dialog').close());
$('#task-form').addEventListener('submit', saveTask);
$('#filter-toggle').addEventListener('click', () => { $('#filters').hidden = !$('#filters').hidden; });
$('#search').addEventListener('input', event => { state.query = event.target.value.trim(); render(); });
$('#status-filter').addEventListener('change', event => { state.status = event.target.value; render(); });
$('#priority-filter').addEventListener('change', event => { state.priority = event.target.value; render(); });
$('#due-filter').addEventListener('change', event => { state.dueBefore = event.target.value; render(); });
$('#clear-filters').addEventListener('click', () => { state.status = state.priority = state.dueBefore = ''; $('#status-filter').value = $('#priority-filter').value = $('#due-filter').value = ''; render(); });
$('#sort-toggle').addEventListener('click', () => { state.sort = state.sort === 'due' ? 'priority' : state.sort === 'priority' ? 'newest' : 'due'; $('#sort-toggle').querySelector('span').textContent = state.sort === 'due' ? 'Sort' : state.sort === 'priority' ? 'Priority' : 'Newest'; render(); });
document.querySelectorAll('.nav-link').forEach(button => button.addEventListener('click', () => { state.view = button.dataset.view; state.categoryId = null; state.tab = state.view === 'completed' ? 'done' : 'open'; render(); }));
document.querySelectorAll('.tab').forEach(button => button.addEventListener('click', () => { state.tab = button.dataset.tab; render(); }));
$('#category-list').addEventListener('click', event => { const button = event.target.closest('[data-category]'); if (!button) return; state.categoryId = state.categoryId === button.dataset.category ? null : button.dataset.category; state.view = 'all'; render(); });
$('#task-list').addEventListener('click', async event => {
  const action = event.target.closest('[data-action]')?.dataset.action;
  const row = event.target.closest('[data-id]'); if (!row) return;
  const task = state.tasks.find(item => item.id === Number(row.dataset.id)); if (!task) return;
  if (action === 'edit') openDialog(task);
  if (action === 'toggle') await updateTask(task, { status: task.status === 'DONE' ? 'TODO' : 'DONE' });
  if (action === 'menu') {
    const choice = prompt('Type “edit” to edit, or “delete” to remove this task.');
    if (choice?.toLowerCase() === 'edit') openDialog(task);
    if (choice?.toLowerCase() === 'delete' && confirm(`Delete “${task.title}”?`)) {
      try { await request(`/tasks/${task.id}`, { method: 'DELETE' }); state.tasks = state.tasks.filter(item => item.id !== task.id); render(); toast('Task deleted'); }
      catch (error) { toast(error.message); }
    }
  }
});
$('#task-list').addEventListener('change', event => {
  if (event.target.dataset.action !== 'status') return;
  const row = event.target.closest('[data-id]'); const task = state.tasks.find(item => item.id === Number(row.dataset.id));
  if (task) updateTask(task, { status: event.target.value });
});
$('#login-form').addEventListener('submit', async event => {
  event.preventDefault();
  const errorBox = $('#login-error'); errorBox.hidden = true;
  const header = basicHeader($('#login-email').value, $('#login-password').value);
  try {
    const response = await fetch(`${api}/tasks`, { headers: { Authorization: header } });
    if (!response.ok) throw new Error(response.status === 401 ? 'Email or password is incorrect' : `Sign in failed (${response.status})`);
    state.authHeader = header;
    $('#login-password').value = '';
    $('#auth-dialog').close();
    document.querySelector('.connection-dot').classList.remove('offline');
    await loadData();
  } catch (error) { errorBox.textContent = error.message; errorBox.hidden = false; }
});
$('#logout').addEventListener('click', () => {
  state.authHeader = null; state.tasks = []; state.categories = [];
  $('#task-list').innerHTML = ''; $('#connection-label').textContent = 'Signed out';
  document.querySelector('.connection-dot').classList.add('offline'); showLogin();
});
document.addEventListener('keydown', event => { if ((event.metaKey || event.ctrlKey) && event.key.toLowerCase() === 'k') { event.preventDefault(); $('#search').focus(); } });
loadData();
