// src/Login.jsx
import React, { useState } from 'react';
import api from './api';
import { useNavigate } from 'react-router-dom';

export default function Login() {
    const [username, setUsername] = useState('');
    const [password, setPassword] = useState('');
    const [error, setError] = useState('');
    const navigate = useNavigate();

    const handleLogin = async (e) => {
        e.preventDefault();
        setError('');
        
        try {
            // 1. دریافت توکن
            const res = await api.post('token/', { username, password });
            localStorage.setItem('access_token', res.data.access);
            localStorage.setItem('refresh_token', res.data.refresh);

            // 2. تشخیص نقش کاربر (اگر در توکن نیست، شاید نیاز به اندپوینت جدا باشد اما فعلا فرض بر ادمین است)
            // نکته: در فاز ۱ گفتیم نقش در ریسپانس لاگین یا توکن بیاید. 
            // فعلا برای تست به داشبورد ادمین هدایت میکنیم.
            
            // اگر بک‌اند نقش را برمی‌گرداند:
            if (res.data.role) {
                 localStorage.setItem('role', res.data.role);
                 if (res.data.role === 'ADMIN') navigate('/admin');
                 else navigate('/student');
            } else {
                // پیش‌فرض موقت برای تست
                navigate('/admin'); 
            }

        } catch (err) {
            console.error(err);
            setError('نام کاربری یا رمز عبور اشتباه است، یا سرور جنگو خاموش است.');
        }
    };

    return (
        <div className="flex items-center justify-center min-h-screen bg-gray-100">
            <div className="bg-white p-8 rounded-lg shadow-md w-96">
                <h2 className="text-2xl font-bold mb-6 text-center text-gray-800">ورود به سامانه آزمون</h2>
                {error && <div className="bg-red-100 text-red-700 p-2 mb-4 rounded">{error}</div>}
                <form onSubmit={handleLogin}>
                    <div className="mb-4">
                        <label className="block text-gray-700 mb-2">نام کاربری</label>
                        <input 
                            type="text" 
                            className="w-full p-2 border border-gray-300 rounded focus:outline-none focus:border-blue-500"
                            value={username}
                            onChange={(e) => setUsername(e.target.value)}
                        />
                    </div>
                    <div className="mb-6">
                        <label className="block text-gray-700 mb-2">رمز عبور</label>
                        <input 
                            type="password" 
                            className="w-full p-2 border border-gray-300 rounded focus:outline-none focus:border-blue-500"
                            value={password}
                            onChange={(e) => setPassword(e.target.value)}
                        />
                    </div>
                    <button type="submit" className="w-full bg-blue-600 text-white p-2 rounded hover:bg-blue-700 transition">
                        ورود
                    </button>
                </form>
            </div>
        </div>
    );
}
