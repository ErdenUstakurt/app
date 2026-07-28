import { useState, useEffect } from 'react';
import { useParams, useNavigate } from 'react-router-dom';
import axios from 'axios';
import { toast } from 'sonner';
import { Play, Heart, X, ArrowLeft, Youtube } from 'lucide-react';
import { Button } from '@/components/ui/button';
import Navbar from '@/components/Navbar';

const BACKEND_URL = process.env.REACT_APP_BACKEND_URL;
const API = `${BACKEND_URL}/api`;

function MovieDetailPage({ user }) {
  const { id } = useParams();
  const navigate = useNavigate();
  const [movie, setMovie] = useState(null);
  const [loading, setLoading] = useState(true);
  const [playing, setPlaying] = useState(false);
  const [playingTrailer, setPlayingTrailer] = useState(false);
  const [trailerKey, setTrailerKey] = useState(null);
  const [loadingTrailer, setLoadingTrailer] = useState(false);
  const [isFavorite, setIsFavorite] = useState(false);

  useEffect(() => {
    fetchMovie();
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [id]);

  const fetchMovie = async () => {
    try {
      const token = localStorage.getItem('token');
      const response = await axios.get(`${API}/movies/${id}`, {
        headers: { Authorization: `Bearer ${token}` }
      });
      setMovie(response.data);
      setIsFavorite(response.data.is_favorite);
    } catch (error) {
      toast.error('Film yüklenemedi');
      navigate('/');
    } finally {
      setLoading(false);
    }
  };

  const toggleFavorite = async () => {
    try {
      const token = localStorage.getItem('token');
      if (isFavorite) {
        await axios.delete(`${API}/movies/${id}/favorite`, {
          headers: { Authorization: `Bearer ${token}` }
        });
        toast.success('Favorilerden çıkarıldı');
      } else {
        await axios.post(`${API}/movies/${id}/favorite`, {}, {
          headers: { Authorization: `Bearer ${token}` }
        });
        toast.success('Favorilere eklendi');
      }
      setIsFavorite(!isFavorite);
    } catch (error) {
      toast.error('Bir hata oluştu');
    }
  };

  const saveProgress = async (progress) => {
    try {
      const token = localStorage.getItem('token');
      await axios.post(`${API}/watch-history`, 
        { movie_id: id, progress },
        { headers: { Authorization: `Bearer ${token}` } }
      );
    } catch (error) {
      console.error('Progress save failed:', error);
    }
  };

  const handlePlayTrailer = async () => {
    // If we already have the key (from db or previous fetch), just open modal
    if (trailerKey) {
      setPlayingTrailer(true);
      return;
    }
    setLoadingTrailer(true);
    try {
      const token = localStorage.getItem('token');
      const response = await axios.get(`${API}/movies/${id}/trailer`, {
        headers: { Authorization: `Bearer ${token}` }
      });
      if (response.data.trailer_key) {
        setTrailerKey(response.data.trailer_key);
        setPlayingTrailer(true);
      } else {
        toast.error('Bu film için fragman bulunamadı');
      }
    } catch (error) {
      toast.error('Fragman yüklenemedi');
    } finally {
      setLoadingTrailer(false);
    }
  };

  // Prefetch trailer_key when movie loads
  useEffect(() => {
    if (movie?.trailer_key) {
      setTrailerKey(movie.trailer_key);
    }
  }, [movie]);

  if (loading) {
    return (
      <div className="min-h-screen bg-[#0A0A0A] flex items-center justify-center">
        <div className="text-white">Yüklen iyor...</div>
      </div>
    );
  }

  if (!movie) return null;

  return (
    <div className="min-h-screen bg-[#0A0A0A]" data-testid="movie-detail-page">
      {!playing && !playingTrailer && <Navbar user={user} />}

      {/* Trailer Modal (YouTube iframe) */}
      {playingTrailer && trailerKey && (
        <div className="fixed inset-0 bg-black z-50 flex items-center justify-center" data-testid="trailer-modal">
          <button
            onClick={() => setPlayingTrailer(false)}
            className="absolute top-4 right-4 z-50 bg-black/50 hover:bg-black/70 p-3 rounded-full transition-colors"
            data-testid="close-trailer-button"
          >
            <X size={24} className="text-white" />
          </button>
          <div className="w-full h-full max-w-6xl max-h-[80vh] px-4">
            <iframe
              className="w-full h-full rounded-md"
              src={`https://www.youtube.com/embed/${trailerKey}?autoplay=1&rel=0`}
              title="Fragman"
              frameBorder="0"
              allow="accelerometer; autoplay; clipboard-write; encrypted-media; gyroscope; picture-in-picture"
              allowFullScreen
              data-testid="trailer-iframe"
            />
          </div>
        </div>
      )}

      {playing && movie.video_path ? (
        <div className="fixed inset-0 bg-black z-50">
          <button
            onClick={() => setPlaying(false)}
            className="absolute top-4 right-4 z-50 bg-black/50 hover:bg-black/70 p-3 rounded-full transition-colors"
            data-testid="close-player-button"
          >
            <X size={24} className="text-white" />
          </button>
          <video
            className="w-full h-full"
            controls
            autoPlay
            onTimeUpdate={(e) => {
              const progress = (e.target.currentTime / e.target.duration) * 100;
              if (progress > 5) saveProgress(progress);
            }}
            data-testid="video-player"
          >
            <source src={`${API}/movies/${id}/stream`} type="video/mp4" />
          </video>
        </div>
      ) : (
        <>
          {/* Hero Section */}
          <div className="relative h-[80vh] w-full">
            <div
              className="absolute inset-0 bg-cover bg-center"
              style={{
                backgroundImage: movie.backdrop_url
                  ? `url(${movie.backdrop_url})`
                  : `url(${movie.poster_url})`,
              }}
            />
            <div className="absolute inset-0 bg-gradient-to-t from-[#0A0A0A] via-[#0A0A0A]/40 to-transparent" />
            
            <button
              onClick={() => navigate('/')}
              className="absolute top-24 left-8 bg-black/50 hover:bg-black/70 p-3 rounded-full transition-colors z-10"
              data-testid="back-button"
            >
              <ArrowLeft size={24} className="text-white" />
            </button>

            <div className="absolute bottom-0 left-0 right-0 p-8 md:p-16 lg:p-24">
              <h1 className="bebas-font text-5xl sm:text-7xl lg:text-8xl text-white mb-4" data-testid="movie-title">
                {movie.title}
              </h1>
              
              <div className="flex flex-wrap items-center gap-4 mb-6">
                {movie.release_date && (
                  <span className="text-gray-300">{new Date(movie.release_date).getFullYear()}</span>
                )}
                {movie.rating && (
                  <span className="text-[#F9182A] font-semibold">★ {movie.rating.toFixed(1)}</span>
                )}
                {movie.duration && (
                  <span className="text-gray-300">{movie.duration} dk</span>
                )}
              </div>

              <p className="text-base text-gray-300 max-w-2xl mb-8" data-testid="movie-overview">
                {movie.overview || 'Açıklama yok.'}
              </p>

              <div className="flex flex-wrap gap-4">
                {movie.video_path && (
                  <Button
                    onClick={() => setPlaying(true)}
                    className="bg-[#F9182A] hover:bg-[#E50914] text-white px-8 py-6 text-lg font-semibold rounded-md"
                    data-testid="play-button"
                  >
                    <Play size={24} className="mr-2" fill="white" />
                    Filmi İzle
                  </Button>
                )}

                <Button
                  onClick={handlePlayTrailer}
                  disabled={loadingTrailer}
                  className={movie.video_path
                    ? "bg-white/20 hover:bg-white/30 backdrop-blur-md text-white px-8 py-6 text-lg font-semibold rounded-md"
                    : "bg-[#F9182A] hover:bg-[#E50914] text-white px-8 py-6 text-lg font-semibold rounded-md"}
                  data-testid="trailer-button"
                >
                  <Youtube size={24} className="mr-2" />
                  {loadingTrailer ? 'Yükleniyor...' : 'Fragmanı İzle'}
                </Button>

                <Button
                  onClick={toggleFavorite}
                  className="bg-white/20 hover:bg-white/30 backdrop-blur-md text-white px-8 py-6 text-lg font-semibold rounded-md"
                  data-testid="favorite-button"
                >
                  <Heart size={24} className="mr-2" fill={isFavorite ? '#F9182A' : 'none'} />
                  {isFavorite ? 'Favorilerden Çıkar' : 'Favorilere Ekle'}
                </Button>
              </div>

              {!movie.video_path && (
                <p className="text-sm text-gray-400 mt-4 max-w-2xl" data-testid="no-video-info">
                  <span className="text-[#F9182A]">ℹ</span> Bu film için tam sürüm henüz yüklenmedi. Şu an fragmanını izleyebilirsiniz. Tam filmi izlemek için admin panelinden MP4 dosyası yüklenmesi gerekir.
                </p>
              )}
            </div>
          </div>

          {/* Movie Details */}
          <div className="px-8 md:px-16 lg:px-24 py-12">
            {movie.genres && movie.genres.length > 0 && (
              <div className="mb-8">
                <h3 className="text-2xl font-semibold text-white mb-4">Türler</h3>
                <div className="flex flex-wrap gap-2">
                  {movie.genres.map((genre, index) => (
                    <span
                      key={index}
                      className="bg-[#141414] border border-white/10 px-4 py-2 rounded-full text-sm text-gray-300"
                      data-testid={`genre-badge-${index}`}
                    >
                      {genre}
                    </span>
                  ))}
                </div>
              </div>
            )}

            {movie.cast && movie.cast.length > 0 && (
              <div className="mb-8">
                <h3 className="text-2xl font-semibold text-white mb-4">Oyuncular</h3>
                <div className="flex flex-wrap gap-2">
                  {movie.cast.map((actor, index) => (
                    <span
                      key={index}
                      className="bg-[#141414] border border-white/10 px-4 py-2 rounded-md text-sm text-gray-300"
                      data-testid={`cast-member-${index}`}
                    >
                      {actor}
                    </span>
                  ))}
                </div>
              </div>
            )}
          </div>
        </>
      )}
    </div>
  );
}

export default MovieDetailPage;
