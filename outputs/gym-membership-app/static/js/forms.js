// Prevent accidental double-submits on POST forms and provide immediate feedback.
document.addEventListener('submit', (event) => {
  const form = event.target;
  if (!(form instanceof HTMLFormElement) || event.defaultPrevented) return;
  if ((form.method || 'get').toLowerCase() !== 'post') return;

  const button = form.querySelector('button[type="submit"], button:not([type])');
  if (!button || button.disabled) return;
  button.dataset.originalLabel = button.textContent.trim();
  button.disabled = true;
  button.setAttribute('aria-busy', 'true');
  button.textContent = button.dataset.loadingLabel || 'Saving…';
});

// Password visibility toggles on auth forms.
document.addEventListener('click', (event) => {
  const toggle = event.target.closest('[data-toggle-password]');
  if (!toggle) return;
  const input = document.getElementById(toggle.dataset.togglePassword);
  if (!input) return;
  const show = input.type === 'password';
  input.type = show ? 'text' : 'password';
  toggle.textContent = show ? 'Hide' : 'Show';
  toggle.setAttribute('aria-pressed', String(show));
});
