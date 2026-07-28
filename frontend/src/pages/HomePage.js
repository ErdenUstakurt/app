import { useState, useEffect } from 'react';
import { useNavigate } from 'react-router-dom';
import axios from 'axios';
import { toast } from 'sonner';
import Navbar from '@/components/Navbar';
import MovieRow from '@/components/MovieRow';
import HeroSection from '@/components/HeroSection';
import { Input } from '@/components/ui/input';
import { Search, X } from 'lucide-react';

const BACKEND_URL = process.env.REACT_APP_BACKEND_URL;
const API = `${BACKEND_URL}/api`;

function HomePage({ user, setUser }) {
  const [rows, setRows] = useState(null);
  const [heroMovie, setHeroMovie] = useState(null);
  const [searchQuery, setSearchQuery] = useState('');
  const [searchResults, setSearchResults] = useState([]);
  const [searching, setSearching] = useState(false);
  const [loading, setLoading] = useState(true);
  const navigate = useNavigate();

  useEffect(() => {
    fetchHomeData();
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, []);

  useEffect(() => {
    if (!searchQuery) {
      setSearchResults([]);
      return;
    }
    const timeout = setTimeout(() => {
      performSearch();
    }, 400);
    return () => clearTimeout(timeout);
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [searchQuery]);

  const fetchHomeData = async () => {
    try {
      const token = localStorage.getItem('token');
      const response = await axios.get(`${API}/home/rows`, {
        headers: { Authorization: `Bearer ${token}` }
      });
      setRows(response.data);

      // Pick a random hero from trending
      const trending = response.data.trending || [];
      const withBackdrop = trending.filter(m => m.backdrop_url);
      if (withBackdrop.length > 0) {
        setHeroMovie(withBackdrop[Math.floor(Math.random() * Math.min(5, withBackdrop.length))]);
      } else if (trending.length > 0) {
        setHeroMovie(trending[0]);
      }
    } catch (error) {
      toast.error('Ana sayfa yüklenemedi');
    } finally {
      setLoading(false);
    }
  };

  const performSearch = async () => {
    setSearching(true);
    try {
      const token = localStorage.getItem('token');
      const response = await axios.get(`${API}/movies?search=${encodeURIComponent(searchQuery)}`, {
        headers: { Authorization: `Bearer ${token}` }
      });
      setSearchResults(response.data.slice(0, 30));
    } catch (error) {
      console.error('Search failed');
    } finally {
      setSearching(false);
    }
  };

  const handleMovieClick = (movie) => {
    navigate(`/movie/${movie.id}`);
  };

  const handleSeriesClick = (series) => {
    navigate(`/series/${series.id}`);
  };

  if (loading) {
    return (
      <div className="min-h-screen bg-[#0A0A0A]">
        <Navbar user={user} setUser={setUser} />
        <div className="pt-24 px-4 md:px-12">
          <div className="h-[70vh] bg-[#141414] rounded-md animate-pulse mb-12" />
          {[...Array(3)].map((_, i) => (
            <div key={i} className="mb-12">
              <div className="h-8 w-48 bg-[#141414] rounded animate-pulse mb-4" />
              <div className="flex gap-4">
                {[...Array(6)].map((_, j) => (
                  <div key={j} className="w-52 aspect-[2/3] bg-[#141414] rounded-md animate-pulse flex-shrink-0" />
                ))}
              </div>
            </div>
          ))}
        </div>
      </div>
    );
  }

  return (
    <div className="min-h-screen bg-[#0A0A0A]" data-testid="home-page">
      <Navbar user={user} setUser={setUser} />

      {/* Hero */}
      {heroMovie && !searchQuery && (
        <HeroSection movie={heroMovie} onPlay={() => handleMovieClick(heroMovie)} />
      )}

      {/* Search Bar */}
      <div className={`px-4 md:px-12 ${searchQuery ? 'pt-24 pb-6' : 'py-8'}`}>
        <div className="relative max-w-2xl">
          <Search className="absolute left-4 top-1/2 transform -translate-y-1/2 text-gray-400" size={20} />
          <Input
            type="text"
            placeholder="Film ara..."
            value={searchQuery}
            onChange={(e) => setSearchQuery(e.target.value)}
            className="bg-[#141414] border-white/10 text-white pl-12 pr-12 h-12 rounded-md"
            data-testid="search-input"
          />
          {searchQuery && (
            <button
              onClick={() => setSearchQuery('')}
              className="absolute right-4 top-1/2 transform -translate-y-1/2 text-gray-400 hover:text-white"
              data-testid="clear-search"
            >
              <X size={20} />
            </button>
          )}
        </div>
      </div>

      {/* Search Results OR Category Rows */}
      {searchQuery ? (
        <div className="px-4 md:px-12 pb-12">
          <h2 className="bebas-font text-3xl text-white mb-6">
            "{searchQuery}" için sonuçlar {searching && <span className="text-sm text-gray-400 ml-2">Aranıyor...</span>}
          </h2>
          {searchResults.length === 0 && !searching ? (
            <p className="text-gray-400 text-lg py-12 text-center">Film bulunamadı</p>
          ) : (
            <div className="grid grid-cols-2 sm:grid-cols-3 md:grid-cols-4 lg:grid-cols-5 xl:grid-cols-6 gap-4 md:gap-6" data-testid="search-results-grid">
              {searchResults.map((movie) => {
                const posterUrl = movie.poster_url || 'https://via.placeholder.com/300x450/141414/666666?text=No+Poster';
                return (
                  <div
                    key={movie.id}
                    onClick={() => handleMovieClick(movie)}
                    className="relative aspect-[2/3] bg-[#141414] border border-white/5 rounded-md overflow-hidden cursor-pointer group transition-transform hover:scale-105"
                    data-testid={`search-result-${movie.id}`}
                  >
                    <img src={posterUrl} alt={movie.title} className="w-full h-full object-cover" loading="lazy" />
                    <div className="absolute inset-0 bg-black/70 opacity-0 group-hover:opacity-100 transition-opacity flex flex-col items-center justify-center p-3 pointer-events-none">
                      <h3 className="text-white text-center font-semibold text-sm">{movie.title}</h3>
                    </div>
                  </div>
                );
              })}
            </div>
          )}
        </div>
      ) : rows && (
        <div className="pb-16 -mt-32 relative z-10">
          {/* Continue Watching */}
          {rows.continue_watching && rows.continue_watching.length > 0 && (
            <MovieRow
              title="Kaldığınız Yerden Devam Edin"
              items={rows.continue_watching}
              onItemClick={handleMovieClick}
              showProgress={true}
            />
          )}

          {/* Trending */}
          <MovieRow
            title="Trend Filmler"
            items={rows.trending}
            onItemClick={handleMovieClick}
          />

          {/* Popular Series */}
          {rows.popular_series && rows.popular_series.length > 0 && (
            <MovieRow
              title="Popüler Diziler"
              items={rows.popular_series}
              onItemClick={handleSeriesClick}
            />
          )}

          {/* Popular */}
          <MovieRow
            title="Yeni Eklenen Filmler"
            items={rows.popular}
            onItemClick={handleMovieClick}
          />

          {/* Genre Rows */}
          {rows.genre_rows && Object.entries(rows.genre_rows).map(([genre, movies]) => (
            movies.length > 0 && (
              <MovieRow
                key={genre}
                title={genre}
                items={movies}
                onItemClick={handleMovieClick}
              />
            )
          ))}
        </div>
      )}
    </div>
  );
}

export default HomePage;
