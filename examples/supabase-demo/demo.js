import { createClient } from 'https://esm.sh/@supabase/supabase-js@2';
import { SUPABASE_URL, SUPABASE_PUBLISHABLE_KEY } from './config.js';

let client = null;
let visibleTasks = [];
let loadTimer = null;
const $ = selector => document.querySelector(selector);
const notice = message => {
  const el = $('#notice');
  el.textContent = message;
  el.classList.add('show');
  clearTimeout(notice.timer);
  notice.timer = setTimeout(() => el.classList.remove('show'), 3200);
};

function showError(error) {
  console.error(error);
  const message = error?.message || 'The Supabase request failed. Check the URL, key, network, grants and RLS policies.';
  $('#task-state').textContent = `Request failed: ${message}`;
  notice(message);
}

function setCategoryOptions(select, categories) {
  select.replaceChildren();
  for (const category of categories) {
    select.add(new Option(category.name, category.id));
  }
}

async function ensureCategories() {
  const result = await client.from('direct_categories').select('id,name,color').order('name');
  if (result.error) throw result.error;
  if (result.data.length > 0) return result.data;

  const inserted = await client.from('direct_categories').insert([
    { name: 'Work', color: '#5278f6' },
    { name: 'Study', color: '#9966e8' },
    { name: 'Personal', color: '#25a982' },
    { name: 'Ideas', color: '#e39b34' }
  ]).select('id,name,color');
  if (inserted.error) throw inserted.error;
  return inserted.data;
}

async function openWorkspace(user) {
  $('#auth-panel').hidden = true;
  $('#tasks-panel').hidden = false;
  $('#user-email').textContent = user.email || 'Signed-in user';
  $('#task-state').textContent = 'Loading your workspace…';
  const categories = await ensureCategories();
  setCategoryOptions($('#task-category'), categories);
  setCategoryOptions($('#edit-category'), categories);
  await loadTasks();
}

function createButton(text, action, className = 'secondary') {
  const button = document.createElement('button');
  button.type = 'button';
  button.className = className;
  button.dataset.action = action;
  button.textContent = text;
  return button;
}

function renderTasks(tasks) {
  const fragment = document.createDocumentFragment();
  for (const task of tasks) {
    const row = document.createElement('article');
    row.className = 'task-row';
    row.dataset.id = task.id;

    const toggle = createButton(task.status === 'DONE' ? 'Done' : 'Complete', 'toggle', 'task-toggle');
    toggle.classList.toggle('done', task.status === 'DONE');
    toggle.setAttribute('aria-label', task.status === 'DONE' ? `Reopen ${task.title}` : `Complete ${task.title}`);

    const main = document.createElement('div');
    main.className = 'task-main';
    const title = document.createElement('span');
    title.className = 'task-title';
    title.classList.toggle('done', task.status === 'DONE');
    title.textContent = task.title;
    main.append(title);
    if (task.description) {
      const description = document.createElement('small');
      description.className = 'task-description';
      description.textContent = task.description;
      main.append(description);
    }

    const category = document.createElement('span');
    category.className = 'task-tag';
    category.textContent = task.direct_categories?.name || 'Uncategorized';
    const priority = document.createElement('span');
    priority.className = 'task-tag';
    priority.textContent = task.priority;
    const status = document.createElement('span');
    status.className = 'task-tag';
    status.textContent = task.status.replace('_', ' ');
    const due = document.createElement('span');
    due.className = 'task-due';
    due.textContent = task.due_date || 'No due date';

    const actions = document.createElement('div');
    actions.className = 'task-actions';
    actions.append(createButton('Edit', 'edit'));
    actions.append(createButton('Delete', 'delete', 'delete'));
    row.append(toggle, main, category, priority, status, due, actions);
    fragment.append(row);
  }
  $('#rows').replaceChildren(fragment);
}

async function loadTasks() {
  if (!client) return;
  $('#task-state').textContent = 'Loading tasks…';
  const search = $('#task-search').value.trim();
  const status = $('#status-filter').value;
  const priority = $('#priority-filter').value;
  let request = client.from('direct_tasks')
    .select('id,title,description,status,priority,due_date,category_id,direct_categories(name,color)')
    .order('created_at', { ascending: false });
  if (search) request = request.ilike('title', `%${search}%`);
  if (status !== 'ALL') request = request.eq('status', status);
  if (priority !== 'ALL') request = request.eq('priority', priority);
  const { data, error } = await request;
  if (error) throw error;
  visibleTasks = data || [];
  renderTasks(visibleTasks);
  $('#task-state').textContent = visibleTasks.length === 1 ? '1 task' : `${visibleTasks.length} tasks`;
}

function scheduleLoad() {
  clearTimeout(loadTimer);
  loadTimer = setTimeout(() => loadTasks().catch(showError), 250);
}

async function withBusy(button, label, action) {
  const original = button.textContent;
  button.disabled = true;
  button.textContent = label;
  try {
    await action();
  } catch (error) {
    showError(error);
  } finally {
    button.disabled = false;
    button.textContent = original;
  }
}

$('#connect').addEventListener('click', event => withBusy(event.currentTarget, 'Connecting…', async () => {
  const rawUrl = $('#project-url').value.trim().replace(/\/$/, '');
  const key = $('#publishable-key').value.trim();
  let parsedUrl;
  try { parsedUrl = new URL(rawUrl); } catch { throw new Error('Enter a valid Supabase project URL.'); }
  if (parsedUrl.protocol !== 'https:' || !key) throw new Error('Enter an HTTPS project URL and its publishable key.');
  client = createClient(rawUrl, key, { auth: { persistSession: false, autoRefreshToken: false } });
  $('#auth-panel').hidden = false;
  $('#setup-panel').classList.add('connected');
  notice('Project client ready. Sign in to load your private data.');
}));

async function signIn(signUp) {
  const email = $('#email').value.trim();
  const password = $('#password').value;
  if (!client) throw new Error('Connect a Supabase project first.');
  const result = signUp
    ? await client.auth.signUp({ email, password, options: { emailRedirectTo: window.location.href.split('?')[0] } })
    : await client.auth.signInWithPassword({ email, password });
  if (result.error) throw result.error;
  if (result.data.user && result.data.session) {
    await openWorkspace(result.data.user);
    notice(signUp ? 'Account created and signed in.' : 'Signed in. Tasks are loaded through Supabase REST.');
  } else {
    notice('Account created. Confirm the email, then sign in.');
  }
}

$('#sign-in').addEventListener('click', event => withBusy(event.currentTarget, 'Signing in…', () => signIn(false)));
$('#sign-up').addEventListener('click', event => withBusy(event.currentTarget, 'Creating…', () => signIn(true)));

$('#task-form').addEventListener('submit', async event => {
  event.preventDefault();
  const title = $('#task-title').value.trim();
  if (!title) { notice('Enter a task title before saving.'); $('#task-title').focus(); return; }
  const button = $('#create-task');
  await withBusy(button, 'Saving…', async () => {
    const row = {
      title,
      description: $('#task-description').value.trim() || null,
      status: 'TODO',
      priority: $('#task-priority').value,
      due_date: $('#task-due').value || null,
      category_id: $('#task-category').value
    };
    const { error } = await client.from('direct_tasks').insert(row);
    if (error) throw error;
    $('#task-form').reset();
    await loadTasks();
    notice('Task created by a direct REST request.');
  });
});

function openEditor(task) {
  $('#edit-id').value = task.id;
  $('#edit-title').value = task.title;
  $('#edit-description').value = task.description || '';
  $('#edit-status').value = task.status;
  $('#edit-priority').value = task.priority;
  $('#edit-due').value = task.due_date || '';
  $('#edit-category').value = task.category_id;
  $('#edit-dialog').showModal();
}

$('#rows').addEventListener('click', async event => {
  const button = event.target.closest('button[data-action]');
  const row = button?.closest('[data-id]');
  if (!button || !row) return;
  const task = visibleTasks.find(item => String(item.id) === row.dataset.id);
  if (!task) return;
  const action = button.dataset.action;
  if (action === 'edit') { openEditor(task); return; }
  if (action === 'delete' && !window.confirm(`Delete “${task.title}”?`)) return;
  await withBusy(button, action === 'delete' ? 'Deleting…' : 'Saving…', async () => {
    if (action === 'toggle') {
      const status = task.status === 'DONE' ? 'TODO' : 'DONE';
      const { error } = await client.from('direct_tasks').update({ status, updated_at: new Date().toISOString() }).eq('id', task.id);
      if (error) throw error;
    } else if (action === 'delete') {
      const { error } = await client.from('direct_tasks').delete().eq('id', task.id);
      if (error) throw error;
    }
    await loadTasks();
    notice(action === 'delete' ? 'Task deleted.' : 'Task status updated.');
  });
});

$('#edit-form').addEventListener('submit', async event => {
  event.preventDefault();
  const title = $('#edit-title').value.trim();
  if (!title) { notice('A task title is required.'); $('#edit-title').focus(); return; }
  await withBusy($('#save-edit'), 'Saving…', async () => {
    const id = $('#edit-id').value;
    const update = {
      title,
      description: $('#edit-description').value.trim() || null,
      status: $('#edit-status').value,
      priority: $('#edit-priority').value,
      due_date: $('#edit-due').value || null,
      category_id: $('#edit-category').value,
      updated_at: new Date().toISOString()
    };
    const { data, error } = await client.from('direct_tasks').update(update).eq('id', id).select('id').single();
    if (error) throw error;
    if (!data) throw new Error('No row was updated. Check that the signed-in user owns this task.');
    $('#edit-dialog').close();
    await loadTasks();
    notice('Task updated through Supabase REST.');
  });
});

$('#cancel-edit').addEventListener('click', () => $('#edit-dialog').close());
$('#task-search').addEventListener('input', scheduleLoad);
$('#status-filter').addEventListener('change', scheduleLoad);
$('#priority-filter').addEventListener('change', scheduleLoad);
$('#clear-filters').addEventListener('click', () => {
  $('#task-search').value = '';
  $('#status-filter').value = 'ALL';
  $('#priority-filter').value = 'ALL';
  loadTasks().catch(showError);
});
$('#sign-out').addEventListener('click', event => withBusy(event.currentTarget, 'Signing out…', async () => {
  const { error } = await client.auth.signOut();
  if (error) throw error;
  visibleTasks = [];
  $('#rows').replaceChildren();
  $('#tasks-panel').hidden = true;
  $('#auth-panel').hidden = false;
  $('#password').value = '';
  notice('Signed out.');
}));


// Connect to the project's public browser API by default.
if (SUPABASE_URL && SUPABASE_PUBLISHABLE_KEY) {
  $('#project-url').value = SUPABASE_URL;
  $('#publishable-key').value = SUPABASE_PUBLISHABLE_KEY;
  $('#auth-panel .setup-title > span').textContent = '01';
  $('#setup-panel').hidden = true;
  $('#connect').click();
}
