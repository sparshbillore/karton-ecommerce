import axios from 'axios';

// Base URL comes from env in build time. For dev, you can set
// REACT_APP_API_URL=http://localhost:8000
// You may include /api in the base or keep it in request paths.
const API_BASE = process.env.REACT_APP_API_URL || '';

const client = axios.create({
  baseURL: API_BASE,
  withCredentials: false,
  headers: {
    'Content-Type': 'application/json',
  },
});

export default client;


