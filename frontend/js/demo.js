// Demo mode: a small copy of the API that keeps its data in this browser only.
// It follows the same rules as backend/app/api/v1.
import { today } from './dates.js';

const STORE = 'carhive_demo';
export const DEMO_PASSWORD = 'demo1234';

const users = [
    { id: 1, email: 'owner@carhive.demo', full_name: 'Demo Owner', role: 'DEALER' },
    { id: 2, email: 'renter@carhive.demo', full_name: 'Demo Renter', role: 'CLIENT' }
];

const cars = [
    ['Volkswagen', 'Polo', 2019, 'Hatchback', 5, 1800, 'Hyderabad', 'polo', 'Manual, Petrol, Bluetooth'],
    ['Honda', 'CR-V', 2018, 'SUV', 5, 3500, 'Bangalore', 'crv', 'Automatic, Petrol, Reverse camera'],
    ['Toyota', 'Camry', 2020, 'Sedan', 5, 4200, 'Delhi', 'camry', 'Automatic, Hybrid, Cruise control'],
    ['Tesla', 'Model 3', 2021, 'Electric', 5, 6500, 'Mumbai', 'model3', 'Automatic, Electric, Glass roof'],
    ['Fiat', '500', 2017, 'Hatchback', 4, 1500, 'Pune', 'fiat500', 'Manual, Petrol, Easy to park'],
    ['Ford', 'Expedition', 2019, 'SUV', 8, 5800, 'Hyderabad', 'expedition', 'Automatic, Petrol, Three rows'],
    ['BMW', 'M5', 2020, 'Luxury', 5, 12000, 'Mumbai', 'm5', 'Automatic, Petrol, Leather seats'],
    ['Ford', 'Mustang', 2018, 'Luxury', 4, 9500, 'Chennai', 'mustang', 'Automatic, Petrol, Sport mode']
].map(([make, model, year, car_type, seaters, price_per_day, location, photo, features], i) => ({
    id: i + 1, make, model, year, name: `${make} ${model}`, car_type, seaters, price_per_day, location,
    photo: `images/${photo}.jpg`, features, availability_status: true, owner_id: 1
}));

const load = () => JSON.parse(localStorage.getItem(STORE)) ?? { cars, bookings: [], nextId: 100 };
const save = (data) => localStorage.setItem(STORE, JSON.stringify(data));
const fail = (status, message) => { throw Object.assign(new Error(message), { status }); };

export async function demoRequest(method, path, body, token) {
    const db = load();
    const url = new URL(path, 'http://demo');
    const [, area, id, action] = url.pathname.split('/');
    const user = users.find((u) => token === `demo:${u.id}`);
    const needUser = () => user ?? fail(401, 'Please log in');
    const show = (car) => car && { ...car, owner: { full_name: users[0].full_name } };
    const withCar = (b) => ({ ...b, car: show(db.cars.find((c) => c.id === b.car_id)) });
    const findCar = () => db.cars.find((c) => c.id === Number(id)) ?? fail(404, 'Car not found');
    const ownCar = () => {
        const car = findCar();
        return car.owner_id === needUser().id ? car : fail(403, 'This is not your car');
    };

    if (area === 'auth') {
        if (id === 'login') {
            const found = users.find((u) => u.email === body.get('username').trim().toLowerCase());
            if (!found || body.get('password') !== DEMO_PASSWORD) fail(401, 'Only the demo accounts work in demo mode');
            return { access_token: `demo:${found.id}` };
        }
        if (id === 'register') fail(400, 'New accounts are off in demo mode. Please use a demo account.');
        return needUser();
    }

    if (area === 'cars') {
        if (method === 'GET') {
            if (id === 'my') return db.cars.filter((c) => c.owner_id === needUser().id).map(show);
            if (action === 'booked-dates') {
                return db.bookings.filter((b) => b.car_id === Number(id) && b.status !== 'CANCELLED')
                    .sort((a, b) => a.start_date.localeCompare(b.start_date));
            }
            if (id) return show(findCar());
            const q = Object.fromEntries(url.searchParams);
            return db.cars.filter((c) =>
                (!q.location || c.location.toLowerCase().includes(q.location.toLowerCase())) &&
                (!q.car_type || c.car_type === q.car_type) &&
                (!q.seaters || c.seaters >= Number(q.seaters)) &&
                (!q.max_price || c.price_per_day <= Number(q.max_price))).map(show);
        }
        if (needUser().role !== 'DEALER') fail(403, 'Only car owners can do this');
        if (method === 'POST') {
            const car = { ...body, id: db.nextId++, name: `${body.make} ${body.model}`, availability_status: true, owner_id: user.id };
            db.cars.push(car);
            save(db);
            return show(car);
        }
        const car = ownCar();
        if (method === 'PUT') Object.assign(car, body);
        if (method === 'DELETE') {
            if (db.bookings.some((b) => b.car_id === car.id)) {
                fail(409, 'This car has bookings. Mark it as unavailable instead of deleting it.');
            }
            db.cars = db.cars.filter((c) => c !== car);
        }
        save(db);
        return show(car);
    }

    if (area === 'bookings' && id === 'my') {
        return db.bookings.filter((b) => b.customer_id === needUser().id).reverse().map(withCar);
    }

    if (area === 'bookings' && !id) {
        const { car_id, start_date, end_date } = body;
        const car = db.cars.find((c) => c.id === car_id) ?? fail(404, 'Car not found');
        if (car.owner_id === needUser().id) fail(400, 'You cannot book your own car');
        if (!car.availability_status) fail(400, 'This car is not available right now');
        if (start_date < today()) fail(400, 'The start date is in the past');
        const days = (new Date(end_date) - new Date(start_date)) / 86400000 + 1;
        if (days < 1) fail(422, 'The end date must not be before the start date');
        if (days > 90) fail(422, 'A booking can be 90 days at most');
        const clash = db.bookings.some((b) => b.car_id === car_id && b.status !== 'CANCELLED'
            && b.start_date <= end_date && b.end_date >= start_date);
        if (clash) fail(409, 'Car is already booked for these dates');
        const booking = { id: db.nextId++, customer_id: user.id, car_id, start_date, end_date, total_price: days * car.price_per_day, status: 'PENDING' };
        db.bookings.push(booking);
        save(db);
        return withCar(booking);
    }

    // What is left: /bookings/:id/cancel and /payments/:id/pay
    const booking = db.bookings.find((b) => b.id === Number(id) && b.customer_id === needUser().id) ?? fail(404, 'Booking not found');
    if (action === 'pay' && booking.status !== 'PENDING') fail(400, 'This booking is not waiting for payment');
    booking.status = action === 'pay' ? 'CONFIRMED' : 'CANCELLED';
    save(db);
    return withCar(booking);
}
