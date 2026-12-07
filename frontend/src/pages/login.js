import { auth } from '../services/auth.js';

export default function renderLogin(container, { onLogin } = {}) {
  const section = document.createElement('section');
  section.className = 'card route-message login-panel';
  const body = document.createElement('div');
  body.className = 'card-body';
  const title = document.createElement('h2');
  title.textContent = 'Connexion';
  const form = document.createElement('form');
  const usernameLabel = document.createElement('label');
  usernameLabel.htmlFor = 'login-username';
  usernameLabel.textContent = "Nom d'utilisateur";
  const username = document.createElement('input');
  username.id = 'login-username'; username.name = 'username'; username.autocomplete = 'username';
  username.required = true; username.maxLength = 64; username.className = 'input';

  const passwordLabel = document.createElement('label');
  passwordLabel.htmlFor = 'login-password'; passwordLabel.textContent = 'Mot de passe';
  const password = document.createElement('input');
  password.id = 'login-password'; password.name = 'password'; password.type = 'password';
  password.autocomplete = 'current-password'; password.required = true; password.maxLength = 128;
  password.className = 'input';

  const submit = document.createElement('button');
  submit.type = 'submit'; submit.className = 'btn btn-primary'; submit.textContent = 'Se connecter';
  const message = document.createElement('p');
  message.setAttribute('role', 'status'); message.setAttribute('aria-live', 'polite');

  const onSubmit = async (event) => {
    event.preventDefault();
    if (!form.reportValidity()) return;
    submit.disabled = true;
    message.textContent = 'Connexion en cours…';
    try {
      await auth.login({ username: username.value, password: password.value });
      password.value = '';
      await onLogin?.();
    } catch (error) {
      message.textContent = error.message || 'Connexion impossible.';
    } finally {
      submit.disabled = false;
    }
  };
  form.addEventListener('submit', onSubmit);
  body.append(title, usernameLabel, username, passwordLabel, password, submit, message);
  section.append(body);
  container.replaceChildren(section);
  username.focus();
  return () => form.removeEventListener('submit', onSubmit);
}
