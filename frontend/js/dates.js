// Dates are kept as plain "2026-01-31" text, in the visitor's own time zone.
const two = (n) => String(n).padStart(2, '0');

export function today(plusDays = 0) {
    const d = new Date();
    d.setDate(d.getDate() + plusDays);
    return `${d.getFullYear()}-${two(d.getMonth() + 1)}-${two(d.getDate())}`;
}

export const countDays = (start, end) => Math.round((new Date(end) - new Date(start)) / 86400000) + 1;

export const showDate = (day) =>
    new Date(`${day}T00:00`).toLocaleDateString('en-IN', { day: 'numeric', month: 'short', year: 'numeric' });

export const showRange = (start, end) => (start === end ? showDate(start) : `${showDate(start)} to ${showDate(end)}`);
