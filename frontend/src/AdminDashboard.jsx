// src/AdminDashboard.jsx
import React from 'react';
import { useNavigate } from 'react-router-dom';

export default function AdminDashboard() {
    const navigate = useNavigate();
    const logout = () => {
        localStorage.clear();
        navigate('/');
    };

    return (
        <div className="p-10">
            <h1 className="text-3xl font-bold text-green-600">داشبورد مدیریت</h1>
            <p className="mt-4">خوش آمدید! ارتباط با سرور برقرار است.</p>
            <button onClick={logout} className="mt-6 bg-red-500 text-white px-4 py-2 rounded">خروج</button>
        </div>
    );
}
