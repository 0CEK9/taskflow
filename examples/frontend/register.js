document.querySelector('#register-form').addEventListener('submit', async event => {
  event.preventDefault();
  const error = document.querySelector('#register-error');
  const success = document.querySelector('#register-success');
  error.hidden = true; success.hidden = true;
  const button = event.currentTarget.querySelector('button[type="submit"]');
  button.disabled = true; button.textContent = 'Creating…';
  try {
    const response = await fetch('/api/v1/auth/register', {
      method: 'POST', headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ email: document.querySelector('#email').value, password: document.querySelector('#password').value })
    });
    const result = await response.json().catch(() => ({}));
    if (!response.ok) {
      const message = result.fieldErrors ? Object.values(result.fieldErrors).join('. ') : result.message;
      throw new Error(message || `Request failed (${response.status})`);
    }
    success.textContent = `${result.message} Sign in with ${result.email}.`;
    success.hidden = false;
    document.querySelector('#password').value = '';
    button.textContent = 'Account created';
  } catch (exception) {
    error.textContent = exception.message;
    error.hidden = false;
    button.disabled = false; button.textContent = 'Create account';
  }
});
