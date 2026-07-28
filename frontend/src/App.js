import { BrowserRouter, Routes, Route, Navigate } from 'react-router-dom';
import { useState, useEffect } from 'react';
import '@/App.css';
import HomePage from '@/pages/HomePage';
import LoginPage from '@/pages/LoginPage';
import RegisterPage from '@/pages/RegisterPage';
import MovieDetailPage from '@/pages/MovieDetailPage';
import FavoritesPage from '@/pages/FavoritesPage';
import WatchHistoryPage from '@/pages/WatchHistoryPage';
import AdminPage from '@/pages/AdminPage';
import SeriesPage from '@/pages/SeriesPage';
import SeriesDetailPage from '@/pages/SeriesDetailPage';
import { Toaster } from 'sonner';

function App() {
  const [user, setUser] = useState(null);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    const token = localStorage.getItem('token');
    const userData = localStorage.getItem('user');
    if (token && userData) {
      setUser(JSON.parse(userData));
    }
    setLoading(false);
  }, []);

  const ProtectedRoute = ({ children }) => {
    if (loading) return <div className="min-h-screen bg-[#0A0A0A] flex items-center justify-center"><div className="text-white">Loading...</div></div>;
    return user ? children : <Navigate to="/login" />;
  };

  const AdminRoute = ({ children }) => {
    if (loading) return <div className="min-h-screen bg-[#0A0A0A] flex items-center justify-center"><div className="text-white">Loading...</div></div>;
    return user && user.role === 'admin' ? children : <Navigate to="/" />;
  };

  return (
    <div className="App">
      <BrowserRouter>
        <Routes>
          <Route path="/login" element={<LoginPage setUser={setUser} />} />
          <Route path="/register" element={<RegisterPage setUser={setUser} />} />
          <Route path="/" element={<ProtectedRoute><HomePage user={user} setUser={setUser} /></ProtectedRoute>} />
          <Route path="/movie/:id" element={<ProtectedRoute><MovieDetailPage user={user} /></ProtectedRoute>} />
          <Route path="/series" element={<ProtectedRoute><SeriesPage user={user} setUser={setUser} /></ProtectedRoute>} />
          <Route path="/series/:id" element={<ProtectedRoute><SeriesDetailPage user={user} /></ProtectedRoute>} />
          <Route path="/favorites" element={<ProtectedRoute><FavoritesPage user={user} setUser={setUser} /></ProtectedRoute>} />
          <Route path="/history" element={<ProtectedRoute><WatchHistoryPage user={user} setUser={setUser} /></ProtectedRoute>} />
          <Route path="/admin" element={<AdminRoute><AdminPage user={user} setUser={setUser} /></AdminRoute>} />
        </Routes>
      </BrowserRouter>
      <Toaster position="top-center" richColors />
    </div>
  );
}

export default App;
