// Every request goes through here. When the server cannot be reached, the visitor gets
// demo mode: the same screens, with sample data kept in their own browser.
import { API_URL, WAIT_MS } from './config.js';
import { demoRequest } from './demo.js';

const TOKEN = 'carhive_token';
const MODE = 'carhive_mode';

export const isLoggedIn = () => Boolean(localStorage.getItem(TOKEN));
export const isDemo = () => sessionStorage.getItem(MODE) === 'demo';

export function logout() {
    localStorage.removeItem(TOKEN);
}

let mode;
function findMode() {
    mode ??= (async () => {
        const saved = sessionStorage.getItem(MODE);
        if (saved) return saved;
        let found = 'demo';
        try {
            const res = await fetch(`${API_URL}/cars/?limit=1`, { signal: AbortSignal.timeout(WAIT_MS) });
            if (res.ok) found = 'live';
        } catch { /* no answer: stay in demo mode */ }
        // A login from one mode means nothing in the other.
        const wasDemo = localStorage.getItem(TOKEN)?.startsWith('demo:');
        if (Boolean(wasDemo) !== (found === 'demo')) logout();
        sessionStorage.setItem(MODE, found);
        return found;
    })();
    return mode;
}

async function liveRequest(method, path, body, token) {
    const form = body instanceof URLSearchParams;
    let res;
    try {
        res = await fetch(API_URL + path, {
            method,
            headers: {
                ...(body && !form && { 'Content-Type': 'application/json' }),
                ...(token && { Authorization: `Bearer ${token}` })
            },
            body: form ? body : body && JSON.stringify(body)
        });
    } catch {
        sessionStorage.removeItem(MODE);
        throw new Error('The server is not answering. Please refresh the page and try again.');
    }
    const data = res.status === 204 ? null : await res.json().catch(() => null);
    if (res.ok) return data;

    const detail = data?.detail;
    const message = Array.isArray(detail) ? detail[0].msg.replace('Value error, ', '') : detail;
    throw Object.assign(new Error(message || 'Something went wrong. Please try again.'), { status: res.status });
}

export async function request(method, path, body) {
    const token = localStorage.getItem(TOKEN);
    const send = (await findMode()) === 'demo' ? demoRequest : liveRequest;
    try {
        return await send(method, path, body, token);
    } catch (error) {
        if (error.status === 401 && token) {
            logout();
            location.href = 'login.html';
        }
        throw error;
    }
}

export async function login(email, password) {
    const data = await request('POST', '/auth/login', new URLSearchParams({ username: email, password }));
    localStorage.setItem(TOKEN, data.access_token);
}

export const ready = findMode;
