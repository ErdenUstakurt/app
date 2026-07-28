import { useState, useEffect } from 'react';
import { useNavigate } from 'react-router-dom';
import axios from 'axios';
import { toast } from 'sonner';
import Navbar from '@/components/Navbar';
import MovieCard from '@/components/MovieCard';
import { Input } from '@/components/ui/input';
import { Search } from 'lucide-react';

const BACKEND_URL = process.env.REACT_APP_BACKEND_URL;
const API = `${BACKEND_URL}/api`;

function SeriesPage({ user, setUser }) {
  const [series, setSeries] = useState([]);
  const [filteredSeries, setFilteredSeries] = useState([]);
  const [searchQuery, setSearchQuery] = useState('');
  const [loading, setLoading] = useState(true);
  const [selectedGenre, setSelectedGenre] = useState('all');
  const navigate = useNavigate();

  const genres = ['Aksiyon & Macera', 'Animasyon', 'Komedi', 'Suç', 'Dram', 'Aile', 'Gizem', 'Bilim Kurgu & Fantastik'];

  useEffect(() => {
    fetchSeries();
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, []);

  useEffect(() => {
    filterSeries();
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [searchQuery, selectedGenre, series]);

  const fetchSeries = async () => {
    try {
      const token = localStorage.getItem('token');
      const response = await axios.get(`${API}/series`, {
        headers: { Authorization: `Bearer ${token}` }
      });
      setSeries(response.data);
      setFilteredSeries(response.data);
    } catch (error) {
      toast.error('Diziler yüklenemedi');
    } finally {
      setLoading(false);
    }
  };

  const filterSeries = () => {
    let filtered = series;
    if (searchQuery) {
      filtered = filtered.filter(s => s.title.toLowerCase().includes(searchQuery.toLowerCase()));
    }
    if (selectedGenre !== 'all') {
      filtered = filtered.filter(s => s.genres.includes(selectedGenre));
    }
    setFilteredSeries(filtered);
  };

  const handleSeriesClick = (seriesId) => {
    navigate(`/series/${seriesId}`);
  };

  return (
    <div className="min-h-screen bg-[#0A0A0A]" data-testid="series-page">
      <Navbar user={user} setUser={setUser} />

      <div className="px-4 md:px-12 py-24">
        <h1 className="bebas-font text-5xl sm:text-6xl text-white mb-8" data-testid="series-title">Diziler</h1>

        <div className="mb-8 space-y-6">
          <div className="relative max-w-2xl">
            <Search className="absolute left-4 top-1/2 transform -translate-y-1/2 text-gray-400" size={20} />
            <Input
              type="text"
              placeholder="Dizi ara..."
              value={searchQuery}
              onChange={(e) => setSearchQuery(e.target.value)}
              className="bg-[#141414] border-white/10 text-white pl-12 h-12 rounded-md"
              data-testid="series-search-input"
            />
          </div>

          <div className="flex flex-wrap gap-3">
            <button
              onClick={() => setSelectedGenre('all')}
              className={`px-6 py-2 rounded-full text-sm font-medium transition-colors ${
                selectedGenre === 'all'
                  ? 'bg-[#F9182A] text-white'
                  : 'bg-[#141414] text-gray-300 hover:bg-[#1F1F1F]'
              }`}
              data-testid="series-genre-all"
            >
              Tümü
            </button>
            {genres.map((genre) => (
              <button
                key={genre}
                onClick={() => setSelectedGenre(genre)}
                className={`px-6 py-2 rounded-full text-sm font-medium transition-colors ${
                  selectedGenre === genre
                    ? 'bg-[#F9182A] text-white'
                    : 'bg-[#141414] text-gray-300 hover:bg-[#1F1F1F]'
                }`}
              >
                {genre}
              </button>
            ))}
          </div>
        </div>

        {loading ? (
          <div className="grid grid-cols-2 sm:grid-cols-3 md:grid-cols-4 lg:grid-cols-5 xl:grid-cols-6 gap-4 md:gap-6">
            {[...Array(12)].map((_, i) => (
              <div key={i} className="aspect-[2/3] bg-[#141414] rounded-md animate-pulse" />
            ))}
          </div>
        ) : filteredSeries.length === 0 ? (
          <div className="text-center py-20">
            <p className="text-gray-400 text-lg">Dizi bulunamadı</p>
          </div>
        ) : (
          <div className="grid grid-cols-2 sm:grid-cols-3 md:grid-cols-4 lg:grid-cols-5 xl:grid-cols-6 gap-4 md:gap-6" data-testid="series-grid">
            {filteredSeries.map((s) => (
              <MovieCard
                key={s.id}
                movie={s}
                onClick={() => handleSeriesClick(s.id)}
              />
            ))}
          </div>
        )}
      </div>
    </div>
  );
}

export default SeriesPage;
