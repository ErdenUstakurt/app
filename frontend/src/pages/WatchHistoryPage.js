import { useState, useEffect } from 'react';
import { useNavigate } from 'react-router-dom';
import axios from 'axios';
import { toast } from 'sonner';
import Navbar from '@/components/Navbar';
import { Play } from 'lucide-react';

const BACKEND_URL = process.env.REACT_APP_BACKEND_URL;
const API = `${BACKEND_URL}/api`;

function WatchHistoryPage({ user, setUser }) {
  const [history, setHistory] = useState([]);
  const [loading, setLoading] = useState(true);
  const navigate = useNavigate();

  useEffect(() => {
    fetchHistory();
  }, []);

  const fetchHistory = async () => {
    try {
      const token = localStorage.getItem('token');
      const response = await axios.get(`${API}/watch-history`, {
        headers: { Authorization: `Bearer ${token}` }
      });
      setHistory(response.data);
    } catch (error) {
      toast.error('İzleme geçmişi yüklenemedi');
    } finally {
      setLoading(false);
    }
  };

  const handleMovieClick = (movieId) => {
    navigate(`/movie/${movieId}`);
  };

  return (
    <div className="min-h-screen bg-[#0A0A0A]" data-testid="history-page">
      <Navbar user={user} setUser={setUser} />

      <div className="px-4 md:px-12 py-24">
        <h1 className="bebas-font text-4xl sm:text-5xl text-white mb-8" data-testid="history-title">İzleme Geçmişim</h1>

        {loading ? (
          <div className="grid grid-cols-2 sm:grid-cols-3 md:grid-cols-4 lg:grid-cols-5 xl:grid-cols-6 gap-4 md:gap-6">
            {[...Array(12)].map((_, i) => (
              <div key={i} className="aspect-[2/3] bg-[#141414] rounded-md animate-pulse" />
            ))}
          </div>
        ) : history.length === 0 ? (
          <div className="text-center py-20">
            <p className="text-gray-400 text-lg">İzleme geçmişiniz boş</p>
          </div>
        ) : (
          <div className="grid grid-cols-2 sm:grid-cols-3 md:grid-cols-4 lg:grid-cols-5 xl:grid-cols-6 gap-4 md:gap-6" data-testid="history-grid">
            {history.map((item) => {
              const movie = item.movie;
              const progress = item.progress || 0;
              const posterUrl = movie.poster_url || 'https://via.placeholder.com/300x450/141414/666666?text=No+Poster';

              return (
                <div
                  key={movie.id}
                  onClick={() => handleMovieClick(movie.id)}
                  className="relative aspect-[2/3] bg-[#141414] border border-white/5 rounded-md overflow-hidden cursor-pointer group transition-transform hover:scale-105"
                  data-testid={`history-item-${movie.id}`}
                >
                  <img
                    src={posterUrl}
                    alt={movie.title}
                    className="w-full h-full object-cover"
                    loading="lazy"
                  />

                  <div className="absolute inset-0 bg-black/70 opacity-0 group-hover:opacity-100 transition-opacity duration-300 flex flex-col items-center justify-center p-4 pointer-events-none">
                    <div className="w-12 h-12 bg-[#F9182A] rounded-full flex items-center justify-center mb-3">
                      <Play size={22} fill="white" className="text-white ml-0.5" />
                    </div>
                    <h3 className="text-white text-center font-semibold text-sm mb-1 line-clamp-2">{movie.title}</h3>
                    <p className="text-[#F9182A] text-xs mt-1">%{Math.round(progress)} izlendi</p>
                  </div>

                  {/* Progress Bar */}
                  <div className="absolute bottom-0 left-0 right-0 h-1 bg-black/60">
                    <div
                      className="h-full bg-[#F9182A]"
                      style={{ width: `${Math.min(progress, 100)}%` }}
                    />
                  </div>
                </div>
              );
            })}
          </div>
        )}
      </div>
    </div>
  );
}

export default WatchHistoryPage;
