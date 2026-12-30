// The address of the API. Change this one line to point the site at another server.
const LOCAL = ['localhost', '127.0.0.1'].includes(location.hostname);
export const API_URL = LOCAL ? 'http://localhost:8000/api/v1' : 'https://carhive.onrender.com/api/v1';

// If the server does not answer in this time, the site offers its demo mode.
export const WAIT_MS = 4000;
