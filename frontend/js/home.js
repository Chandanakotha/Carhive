import { request } from './api.js';
import { $, esc, money, photo, startPage } from './ui.js';

const form = $('#search');
const list = $('#cars');

function card(car) {
    return `
        <a class="card car" href="car.html?id=${car.id}">
            <img src="${photo(car)}" alt="${esc(car.name)}" width="900" height="600" loading="lazy">
            <div class="body">
                <h3>${esc(car.name)}</h3>
                <p class="soft">${esc(car.car_type)}, ${car.seaters} seats, ${esc(car.location)}</p>
                <p class="price"><strong>${money(car.price_per_day)}</strong> a day ${car.availability_status ? '' : '<span class="tag off">Not available</span>'}</p>
            </div>
        </a>`;
}

let latest = 0;
async function show() {
    const turn = ++latest;
    const { sort, ...filters } = Object.fromEntries(new FormData(form));
    const query = new URLSearchParams(Object.entries(filters).filter(([, value]) => value.trim()));
    try {
        const cars = await request('GET', `/cars/?${query}`);
        if (turn !== latest) return; // a newer search has started
        if (sort) cars.sort((a, b) => (a.price_per_day - b.price_per_day) * (sort === 'low' ? 1 : -1));
        $('#count').textContent = `${cars.length} ${cars.length === 1 ? 'car' : 'cars'}`;
        list.innerHTML = cars.map(card).join('') || '<p class="empty">No cars match. Try fewer filters.</p>';
    } catch (error) {
        list.innerHTML = `<p class="empty">${esc(error.message)}</p>`;
    }
}

form.addEventListener('submit', (e) => { e.preventDefault(); show(); });
form.addEventListener('change', show);
form.addEventListener('reset', () => setTimeout(show));
startPage();
show();
