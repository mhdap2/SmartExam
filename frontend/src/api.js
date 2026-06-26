// src/api.js
import axios from 'axios';

const api = axios.create({
    baseURL: 'http://127.0.0.1:8000/api/', // آدرس بک‌اند جنگو
    headers: {
        'Content-Type': 'application/json',
    },
});

// اضافه کردن توکن به هدر تمام درخواست‌ها به صورت خودکار
api.interceptors.request.use(
    (config) => {
        const token = localStorage.getItem('access_token');
        if (token) {
            config.headers['Authorization'] = `Bearer ${token}`;
        }
        return config;
    },
    (error) => {
        return Promise.reject(error);
    }
);

export default api;
