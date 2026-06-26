// src/App.jsx
import React from 'react';
import { BrowserRouter as Router, Routes, Route, Navigate } from 'react-router-dom';
import Login from './Login';
import AdminDashboard from './AdminDashboard';

// کامپوننت محافظت از مسیرها
const PrivateRoute = ({ children }) => {
    const token = localStorage.getItem('access_token');
    return token ? children : <Navigate to="/" />;
};

function App() {
  return (
    <Router>
      <Routes>
        <Route path="/" element={<Login />} />
        <Route 
            path="/admin" 
            element={
                <PrivateRoute>
                    <AdminDashboard />
                </PrivateRoute>
            } 
        />
        {/* مسیر دانشجو را بعدا اضافه می‌کنیم */}
      </Routes>
    </Router>
  );
}

export default App;
