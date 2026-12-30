// Shared by every page: header, messages and small helpers.
import { isDemo, isLoggedIn, logout, ready, request } from './api.js';

export const $ = (selector) => document.querySelector(selector);

// People can type anything into a listing, so it is always escaped before it becomes HTML.
export const esc = (value) => String(value ?? '').replace(/[&<>"']/g, (c) => `&#${c.charCodeAt(0)};`);

export const money = (amount) => `₹${Number(amount).toLocaleString('en-IN')}`;

export const photo = (car) => (/^(https?:\/\/|images\/)/.test(car.photo ?? '') ? esc(car.photo) : 'images/no-photo.svg');

export function toast(message, isError = false) {
    let box = $('#toast');
    if (!box) {
        box = document.createElement('div');
        box.id = 'toast';
        box.setAttribute('role', 'status');
        document.body.append(box);
    }
    box.textContent = message;
    box.className = isError ? 'show error' : 'show';
    clearTimeout(box.timer);
    box.timer = setTimeout(() => { box.className = ''; }, 4500);
}

// Runs a task, stops double clicks while it works, and shows any error.
export async function run(button, task) {
    if (button) button.disabled = true;
    try {
        return await task();
    } catch (error) {
        toast(error.message, true);
    } finally {
        if (button) button.disabled = false;
    }
}

// Draws the header, and returns the user (or null). Pages for members send others to login.
export async function startPage({ members = false } = {}) {
    if (members && !isLoggedIn()) {
        location.replace(`login.html?next=${encodeURIComponent(location.pathname.split('/').pop() + location.search)}`);
        return new Promise(() => {});
    }
    await ready();
    const user = isLoggedIn() ? await request('GET', '/auth/me').catch(() => null) : null;

    const links = [['index.html', 'Browse cars']];
    if (user) links.push(['dashboard.html', 'My bookings']);
    if (user && user.role !== 'CLIENT') links.push(['my-cars.html', 'My cars']);
    const here = location.pathname.split('/').pop() || 'index.html';

    $('header').innerHTML = `
        <div class="wrap bar">
            <a class="logo" href="index.html">CarHive</a>
            <nav aria-label="Main">
                ${links.map(([href, name]) => `<a href="${href}" ${here === href ? 'aria-current="page"' : ''}>${name}</a>`).join('')}
                ${user ? '<button class="link" id="logout">Log out</button>' : '<a class="button small" href="login.html">Log in</a>'}
            </nav>
        </div>
        ${isDemo() ? '<p class="notice">Demo mode: the live server is offline, so you are seeing sample data. Anything you do is saved only in this browser.</p>' : ''}`;
    $('#logout')?.addEventListener('click', () => { logout(); location.href = 'index.html'; });
    return user;
}
