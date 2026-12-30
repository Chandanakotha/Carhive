import { login, request } from './api.js';
import { DEMO_PASSWORD } from './demo.js';
import { $, run, startPage } from './ui.js';

// Only pages of this site are allowed as the next step.
const next = new URLSearchParams(location.search).get('next') ?? '';
const target = /^[a-z-]+\.html(\?id=\d+)?$/.test(next) ? next : 'index.html';

async function enter(email, password) {
    await login(email, password);
    location.href = target;
}

$('#login')?.addEventListener('submit', (e) => {
    e.preventDefault();
    const { email, password } = Object.fromEntries(new FormData(e.target));
    run(e.submitter, () => enter(email, password));
});

$('#register')?.addEventListener('submit', (e) => {
    e.preventDefault();
    const user = Object.fromEntries(new FormData(e.target));
    run(e.submitter, async () => {
        await request('POST', '/auth/register', user);
        await enter(user.email, user.password);
    });
});

document.querySelectorAll('[data-demo]').forEach((button) => {
    button.addEventListener('click', () => run(button, () => enter(`${button.dataset.demo}@carhive.demo`, DEMO_PASSWORD)));
});

startPage();
