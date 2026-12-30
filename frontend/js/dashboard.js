import { request } from './api.js';
import { showRange } from './dates.js';
import { $, esc, money, photo, run, startPage, toast } from './ui.js';

const names = { PENDING: 'Waiting for payment', CONFIRMED: 'Confirmed', CANCELLED: 'Cancelled', COMPLETED: 'Completed' };
const list = $('#bookings');

async function show() {
    const bookings = await request('GET', '/bookings/my');
    list.innerHTML = bookings.map((b) => `
        <article class="card row">
            <img src="${photo(b.car)}" alt="" width="180" height="120">
            <div class="grow">
                <h3><a href="car.html?id=${b.car_id}">${esc(b.car.name)}</a></h3>
                <p class="soft">${showRange(b.start_date, b.end_date)}, ${esc(b.car.location)}</p>
                <p><strong>${money(b.total_price)}</strong> <span class="tag ${b.status.toLowerCase()}">${names[b.status]}</span></p>
            </div>
            <div class="actions">
                ${b.status === 'PENDING' ? `<button class="button small" data-do="payments/${b.id}/pay" data-done="Booking confirmed">Pay (simulated)</button>` : ''}
                ${['PENDING', 'CONFIRMED'].includes(b.status) ? `<button class="button small plain" data-do="bookings/${b.id}/cancel" data-done="Booking cancelled">Cancel</button>` : ''}
            </div>
        </article>`).join('') || '<p class="empty">No bookings yet. <a href="index.html">Find a car</a></p>';
}

list.addEventListener('click', (e) => {
    const button = e.target.closest('[data-do]');
    if (!button) return;
    run(button, async () => {
        await request('POST', `/${button.dataset.do}`);
        toast(button.dataset.done);
        await show();
    });
});

await startPage({ members: true });
run(null, show);
