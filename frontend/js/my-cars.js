import { request } from './api.js';
import { $, esc, money, photo, run, startPage, toast } from './ui.js';

const list = $('#cars');
const form = $('#add');

async function show() {
    const cars = await request('GET', '/cars/my');
    list.innerHTML = cars.map((car) => `
        <article class="card row" data-id="${car.id}">
            <img src="${photo(car)}" alt="" width="180" height="120">
            <div class="grow">
                <h3><a href="car.html?id=${car.id}">${esc(car.name)}</a></h3>
                <p class="soft">${esc(car.location)}, ${money(car.price_per_day)} a day</p>
                <span class="tag ${car.availability_status ? 'confirmed' : 'off'}">${car.availability_status ? 'Available' : 'Not available'}</span>
            </div>
            <div class="actions">
                <button class="button small plain" data-do="price">Change price</button>
                <button class="button small plain" data-do="toggle" data-on="${car.availability_status}">${car.availability_status ? 'Pause' : 'Make available'}</button>
                <button class="button small plain" data-do="delete">Delete</button>
            </div>
        </article>`).join('') || '<p class="empty">You have no cars yet. Add your first one below.</p>';
}

list.addEventListener('click', (e) => {
    const button = e.target.closest('[data-do]');
    if (!button) return;
    const path = `/cars/${button.closest('[data-id]').dataset.id}`;
    run(button, async () => {
        if (button.dataset.do === 'price') {
            const price = Number(prompt('New price for a day, in rupees:'));
            if (!(price > 0)) return;
            await request('PUT', path, { price_per_day: price });
        }
        if (button.dataset.do === 'toggle') await request('PUT', path, { availability_status: button.dataset.on !== 'true' });
        if (button.dataset.do === 'delete') {
            if (!confirm('Delete this car?')) return;
            await request('DELETE', path);
        }
        toast('Saved');
        await show();
    });
});

form.addEventListener('submit', (e) => {
    e.preventDefault();
    run(form.querySelector('button'), async () => {
        const car = Object.fromEntries(new FormData(form));
        for (const key of ['year', 'seaters', 'price_per_day']) car[key] = Number(car[key]);
        await request('POST', '/cars/', car);
        form.reset();
        toast('Car added');
        await show();
    });
});

const user = await startPage({ members: true });
if (user?.role === 'CLIENT') location.replace('index.html');
else run(null, show);
