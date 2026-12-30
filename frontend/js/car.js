import { isLoggedIn, request } from './api.js';
import { countDays, showRange, today } from './dates.js';
import { $, esc, money, photo, run, startPage } from './ui.js';

const id = Number(new URLSearchParams(location.search).get('id'));

async function start() {
    const user = await startPage();
    const [car, taken] = await Promise.all([request('GET', `/cars/${id}`), request('GET', `/cars/${id}/booked-dates`)]);
    document.title = `${car.name} | CarHive`;
    const free = taken.filter((range) => range.end_date >= today());
    const mine = user?.id === car.owner_id;
    const features = (car.features ?? '').split(',').map((f) => f.trim()).filter(Boolean);

    $('main').innerHTML = `
        <a class="back" href="index.html">&larr; All cars</a>
        <div class="split">
            <div>
                <img class="photo" src="${photo(car)}" alt="${esc(car.name)}" width="900" height="600">
                <h1>${esc(car.name)}</h1>
                <p class="soft">${esc([car.year, car.car_type, `${car.seaters} seats`, car.location].filter(Boolean).join(', '))}</p>
                ${features.length ? `<ul class="tags">${features.map((f) => `<li class="tag">${esc(f)}</li>`).join('')}</ul>` : ''}
                ${car.description ? `<p>${esc(car.description)}</p>` : ''}
                <p class="soft">Listed by ${esc(car.owner?.full_name ?? 'the owner')}</p>
            </div>
            <form class="card panel" id="book">
                <p class="price big"><strong>${money(car.price_per_day)}</strong> a day</p>
                <label>From <input type="date" name="start_date" required min="${today()}" value="${today(1)}"></label>
                <label>To <input type="date" name="end_date" required min="${today()}" value="${today(3)}"></label>
                <p id="total" class="total" aria-live="polite"></p>
                <button class="button">Book this car</button>
                <p class="soft small">The first and last day are both counted. Payment is simulated: no real money is taken.</p>
                ${free.length ? `<div class="soft small"><strong>Already booked</strong><br>${free.map((r) => showRange(r.start_date, r.end_date)).join('<br>')}</div>` : ''}
            </form>
        </div>`;

    const form = $('#book');
    const button = form.querySelector('button');
    const total = $('#total');

    function check() {
        const { start_date, end_date } = Object.fromEntries(new FormData(form));
        form.end_date.min = start_date || today();
        const days = countDays(start_date, end_date);
        const clash = free.some((r) => r.start_date <= end_date && r.end_date >= start_date);
        let problem = '';
        if (mine) problem = 'This is your own car.';
        else if (!car.availability_status) problem = 'This car is not available right now.';
        else if (!(days >= 1)) problem = 'Choose an end date on or after the start date.';
        else if (clash) problem = 'Already booked for these dates. Please choose others.';
        total.textContent = problem || `${days} ${days === 1 ? 'day' : 'days'}: ${money(days * car.price_per_day)}`;
        total.classList.toggle('bad', Boolean(problem));
        button.disabled = Boolean(problem);
    }
    form.addEventListener('input', check);
    check();

    form.addEventListener('submit', (e) => {
        e.preventDefault();
        if (!isLoggedIn()) {
            location.href = `login.html?next=${encodeURIComponent(`car.html?id=${id}`)}`;
            return;
        }
        run(button, async () => {
            await request('POST', '/bookings/', { car_id: id, ...Object.fromEntries(new FormData(form)) });
            location.href = 'dashboard.html';
        });
    });
}

start().catch((error) => {
    $('main').innerHTML = `<p class="empty">${esc(error.message)} <a href="index.html">See all cars</a></p>`;
});
