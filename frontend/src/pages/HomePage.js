import { useState, useEffect } from 'react';
import { useNavigate } from 'react-router-dom';
import axios from 'axios';
import { toast } from 'sonner';
import Navbar from '@/components/Navbar';
import MovieCard from '@/components/MovieCard';
import HeroSection from '@/components/HeroSection';
import { Input } from '@/components/ui/input';
import { Search } from 'lucide-react';

const BACKEND_URL = process.env.REACT_APP_BACKEND_URL;
const API = `${BACKEND_URL}/api`;

function HomePage({ user, setUser }) {
  const [movies, setMovies] = useState([]);
  const [filteredMovies, setFilteredMovies] = useState([]);
  const [searchQuery, setSearchQuery] = useState('');
  const [loading, setLoading] = useState(true);
  const [selectedGenre, setSelectedGenre] = useState('all');
  const navigate = useNavigate();

  const genres = ['Aksiyon', 'Komedi', 'Dram', 'Korku', 'Bilim Kurgu', 'Romantik', 'Gerilim'];

  useEffect(() => {
    fetchMovies();
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, []);

  useEffect(() => {
    filterMovies();
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [searchQuery, selectedGenre, movies]);

  const fetchMovies = async () => {
    try {
      const token = localStorage.getItem('token');
      const response = await axios.get(`${API}/movies`, {
        headers: { Authorization: `Bearer ${token}` }
      });
      setMovies(response.data);
      setFilteredMovies(response.data);
    } catch (error) {
      toast.error('Filmler yüklenemedi');
    } finally {
      setLoading(false);
    }
  };

  const filterMovies = () => {
    let filtered = movies;

    if (searchQuery) {
      filtered = filtered.filter(movie =>
        movie.title.toLowerCase().includes(searchQuery.toLowerCase())
      );
    }

    if (selectedGenre !== 'all') {
      filtered = filtered.filter(movie =>
        movie.genres.includes(selectedGenre)
      );
    }

    setFilteredMovies(filtered);
  };

  const handleMovieClick = (movieId) => {
    navigate(`/movie/${movieId}`);
  };

  const featuredMovie = movies[0];

  return (
    <div className="min-h-screen bg-[#0A0A0A]" data-testid="home-page">
      <Navbar user={user} setUser={setUser} />
      
      {featuredMovie && <HeroSection movie={featuredMovie} onPlay={() => handleMovieClick(featuredMovie.id)} />}

      <div className="px-4 md:px-12 py-12">
        {/* Search and Filter */}
        <div className="mb-8 space-y-6">
          <div className="relative max-w-2xl">
            <Search className="absolute left-4 top-1/2 transform -translate-y-1/2 text-gray-400" size={20} />
            <Input
              type="text"
              placeholder="Film ara..."
              value={searchQuery}
              onChange={(e) => setSearchQuery(e.target.value)}
              className="bg-[#141414] border-white/10 text-white pl-12 h-12 rounded-md"
              data-testid="search-input"
            />
          </div>

          {/* Genre Filter */}
          <div className="flex flex-wrap gap-3">
            <button
              onClick={() => setSelectedGenre('all')}
              className={`px-6 py-2 rounded-full text-sm font-medium transition-colors ${
                selectedGenre === 'all'
                  ? 'bg-[#F9182A] text-white'
                  : 'bg-[#141414] text-gray-300 hover:bg-[#1F1F1F]'
              }`}
              data-testid="genre-all-button"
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
                data-testid={`genre-${genre.toLowerCase()}-button`}
              >
                {genre}
              </button>
            ))}
          </div>
        </div>

        {/* Movies Grid */}
        {loading ? (
          <div className="grid grid-cols-2 sm:grid-cols-3 md:grid-cols-4 lg:grid-cols-5 xl:grid-cols-6 gap-4 md:gap-6">
            {[...Array(12)].map((_, i) => (
              <div key={i} className="aspect-[2/3] bg-[#141414] rounded-md animate-pulse" />
            ))}
          </div>
        ) : filteredMovies.length === 0 ? (
          <div className="text-center py-20">
            <p className="text-gray-400 text-lg">Film bulunamadı</p>
          </div>
        ) : (
          <div className="grid grid-cols-2 sm:grid-cols-3 md:grid-cols-4 lg:grid-cols-5 xl:grid-cols-6 gap-4 md:gap-6" data-testid="movies-grid">
            {filteredMovies.map((movie) => (
              <MovieCard
                key={movie.id}
                movie={movie}
                onClick={() => handleMovieClick(movie.id)}
              />
            ))}
          </div>
        )}
      </div>
    </div>
  );
}

export default HomePage;
