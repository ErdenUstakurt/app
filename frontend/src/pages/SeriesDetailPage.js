import { useState, useEffect } from 'react';
import { useParams, useNavigate } from 'react-router-dom';
import axios from 'axios';
import { toast } from 'sonner';
import { Play, Heart, X, ArrowLeft, ChevronDown } from 'lucide-react';
import { Button } from '@/components/ui/button';
import Navbar from '@/components/Navbar';
import {
  Select,
  SelectContent,
  SelectItem,
  SelectTrigger,
  SelectValue,
} from '@/components/ui/select';

const BACKEND_URL = process.env.REACT_APP_BACKEND_URL;
const API = `${BACKEND_URL}/api`;

function SeriesDetailPage({ user }) {
  const { id } = useParams();
  const navigate = useNavigate();
  const [series, setSeries] = useState(null);
  const [episodes, setEpisodes] = useState([]);
  const [seasons, setSeasons] = useState([]);
  const [selectedSeason, setSelectedSeason] = useState('1');
  const [loading, setLoading] = useState(true);
  const [playing, setPlaying] = useState(null); // episode object
  const [isFavorite, setIsFavorite] = useState(false);
  const [nextEpisode, setNextEpisode] = useState(null);
  const [showNextEpisodePrompt, setShowNextEpisodePrompt] = useState(false);
  const [countdown, setCountdown] = useState(10);

  useEffect(() => {
    fetchData();
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [id]);

  const fetchData = async () => {
    try {
      const token = localStorage.getItem('token');
      const [seriesRes, episodesRes] = await Promise.all([
        axios.get(`${API}/series/${id}`, { headers: { Authorization: `Bearer ${token}` } }),
        axios.get(`${API}/series/${id}/episodes`, { headers: { Authorization: `Bearer ${token}` } })
      ]);
      setSeries(seriesRes.data);
      setIsFavorite(seriesRes.data.is_favorite);
      setEpisodes(episodesRes.data);

      // Extract unique season numbers
      const uniqueSeasons = [...new Set(episodesRes.data.map(e => e.season_number))].sort((a, b) => a - b);
      setSeasons(uniqueSeasons);
      if (uniqueSeasons.length > 0) {
        setSelectedSeason(String(uniqueSeasons[0]));
      }
    } catch (error) {
      toast.error('Dizi yüklenemedi');
      navigate('/series');
    } finally {
      setLoading(false);
    }
  };

  const toggleFavorite = async () => {
    try {
      const token = localStorage.getItem('token');
      if (isFavorite) {
        await axios.delete(`${API}/series/${id}/favorite`, {
          headers: { Authorization: `Bearer ${token}` }
        });
        toast.success('Favorilerden çıkarıldı');
      } else {
        await axios.post(`${API}/series/${id}/favorite`, {}, {
          headers: { Authorization: `Bearer ${token}` }
        });
        toast.success('Favorilere eklendi');
      }
      setIsFavorite(!isFavorite);
    } catch (error) {
      toast.error('Bir hata oluştu');
    }
  };

  // Fetch next episode when playing changes
  useEffect(() => {
    if (!playing) {
      setNextEpisode(null);
      setShowNextEpisodePrompt(false);
      return;
    }
    const fetchNext = async () => {
      try {
        const token = localStorage.getItem('token');
        const response = await axios.get(`${API}/episodes/${playing.id}/next`, {
          headers: { Authorization: `Bearer ${token}` }
        });
        setNextEpisode(response.data.next_episode);
      } catch (error) {
        setNextEpisode(null);
      }
    };
    fetchNext();
  }, [playing]);

  // Countdown for next episode auto-play
  useEffect(() => {
    if (!showNextEpisodePrompt || !nextEpisode) return;
    if (countdown <= 0) {
      handlePlayNext();
      return;
    }
    const timer = setTimeout(() => setCountdown((c) => c - 1), 1000);
    return () => clearTimeout(timer);
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [showNextEpisodePrompt, countdown, nextEpisode]);

  const handleVideoEnded = () => {
    if (nextEpisode && nextEpisode.video_path) {
      setCountdown(10);
      setShowNextEpisodePrompt(true);
    }
  };

  const handlePlayNext = () => {
    if (!nextEpisode) return;
    setShowNextEpisodePrompt(false);
    setCountdown(10);
    // Update selected season if changed
    if (nextEpisode.season_number !== playing.season_number) {
      setSelectedSeason(String(nextEpisode.season_number));
    }
    setPlaying(nextEpisode);
  };

  const handleCancelNext = () => {
    setShowNextEpisodePrompt(false);
    setCountdown(10);
  };

  if (loading) {
    return (
      <div className="min-h-screen bg-[#0A0A0A] flex items-center justify-center">
        <div className="text-white">Yükleniyor...</div>
      </div>
    );
  }

  if (!series) return null;

  const currentSeasonEpisodes = episodes.filter(e => e.season_number === parseInt(selectedSeason));

  return (
    <div className="min-h-screen bg-[#0A0A0A]" data-testid="series-detail-page">
      {!playing && <Navbar user={user} />}

      {playing && playing.video_path ? (
        <div className="fixed inset-0 bg-black z-50">
          <button
            onClick={() => setPlaying(null)}
            className="absolute top-4 right-4 z-50 bg-black/50 hover:bg-black/70 p-3 rounded-full transition-colors"
            data-testid="close-player-button"
          >
            <X size={24} className="text-white" />
          </button>
          <div className="absolute top-4 left-4 z-50 bg-black/50 backdrop-blur-md px-4 py-2 rounded-md">
            <p className="text-white text-sm">
              S{playing.season_number} · E{playing.episode_number}: {playing.title}
            </p>
          </div>
          <video
            key={playing.id}
            className="w-full h-full"
            controls
            autoPlay
            onEnded={handleVideoEnded}
            data-testid="video-player"
          >
            <source src={`${API}/episodes/${playing.id}/stream`} type="video/mp4" />
          </video>

          {/* Next Episode Prompt */}
          {showNextEpisodePrompt && nextEpisode && (
            <div className="absolute bottom-24 right-8 z-50 bg-[#141414] border border-white/10 rounded-md p-6 max-w-md shadow-2xl" data-testid="next-episode-prompt">
              <p className="text-xs uppercase tracking-widest text-gray-400 mb-2">Sonraki Bölüm</p>
              <div className="flex gap-4">
                {nextEpisode.still_url && (
                  <img
                    src={nextEpisode.still_url}
                    alt={nextEpisode.title}
                    className="w-32 aspect-video object-cover rounded-md flex-shrink-0"
                  />
                )}
                <div className="flex-1 min-w-0">
                  <p className="text-sm text-gray-400 mb-1">
                    S{nextEpisode.season_number} · E{nextEpisode.episode_number}
                  </p>
                  <h4 className="text-white font-semibold mb-2 line-clamp-2">{nextEpisode.title}</h4>
                </div>
              </div>
              <div className="flex gap-3 mt-4">
                <Button
                  onClick={handlePlayNext}
                  className="flex-1 bg-[#F9182A] hover:bg-[#E50914] text-white font-semibold rounded-md"
                  data-testid="play-next-button"
                >
                  <Play size={16} className="mr-2" fill="white" />
                  Şimdi Oynat ({countdown}s)
                </Button>
                <Button
                  onClick={handleCancelNext}
                  className="bg-white/10 hover:bg-white/20 text-white font-semibold rounded-md"
                  data-testid="cancel-next-button"
                >
                  İptal
                </Button>
              </div>
            </div>
          )}
        </div>
      ) : (
        <>
          {/* Hero */}
          <div className="relative h-[70vh] w-full">
            <div
              className="absolute inset-0 bg-cover bg-center"
              style={{
                backgroundImage: series.backdrop_url
                  ? `url(${series.backdrop_url})`
                  : `url(${series.poster_url})`,
              }}
            />
            <div className="absolute inset-0 bg-gradient-to-t from-[#0A0A0A] via-[#0A0A0A]/40 to-transparent" />

            <button
              onClick={() => navigate('/series')}
              className="absolute top-24 left-8 bg-black/50 hover:bg-black/70 p-3 rounded-full transition-colors z-10"
              data-testid="back-button"
            >
              <ArrowLeft size={24} className="text-white" />
            </button>

            <div className="absolute bottom-0 left-0 right-0 p-8 md:p-16 lg:p-24">
              <h1 className="bebas-font text-5xl sm:text-7xl lg:text-8xl text-white mb-4" data-testid="series-detail-title">
                {series.title}
              </h1>

              <div className="flex flex-wrap items-center gap-4 mb-6">
                {series.first_air_date && (
                  <span className="text-gray-300">{new Date(series.first_air_date).getFullYear()}</span>
                )}
                {series.rating && (
                  <span className="text-[#F9182A] font-semibold">★ {series.rating.toFixed(1)}</span>
                )}
                {series.number_of_seasons > 0 && (
                  <span className="text-gray-300">{series.number_of_seasons} Sezon</span>
                )}
                <span className="text-gray-300">{episodes.length} Bölüm</span>
              </div>

              <p className="text-base text-gray-300 max-w-2xl mb-8">
                {series.overview || 'Açıklama yok.'}
              </p>

              <div className="flex flex-wrap gap-4">
                <Button
                  onClick={toggleFavorite}
                  className="bg-white/20 hover:bg-white/30 backdrop-blur-md text-white px-8 py-6 text-lg font-semibold rounded-md"
                  data-testid="series-favorite-button"
                >
                  <Heart size={24} className="mr-2" fill={isFavorite ? '#F9182A' : 'none'} />
                  {isFavorite ? 'Favorilerden Çıkar' : 'Favorilere Ekle'}
                </Button>
              </div>
            </div>
          </div>

          {/* Season Selector & Episodes */}
          <div className="px-8 md:px-16 lg:px-24 py-12">
            {seasons.length > 0 ? (
              <>
                <div className="flex flex-wrap items-center gap-4 mb-8">
                  <h2 className="bebas-font text-3xl text-white">Bölümler</h2>
                  <Select value={selectedSeason} onValueChange={setSelectedSeason}>
                    <SelectTrigger className="w-40 bg-[#141414] border-white/10 text-white" data-testid="season-select">
                      <SelectValue />
                    </SelectTrigger>
                    <SelectContent className="bg-[#141414] border-white/10 text-white">
                      {seasons.map(s => (
                        <SelectItem key={s} value={String(s)} className="hover:bg-[#1F1F1F]">
                          Sezon {s}
                        </SelectItem>
                      ))}
                    </SelectContent>
                  </Select>
                </div>

                <div className="space-y-4" data-testid="episodes-list">
                  {currentSeasonEpisodes.map((episode) => (
                    <div
                      key={episode.id}
                      className="bg-[#141414] border border-white/5 rounded-md overflow-hidden hover:border-[#F9182A]/30 transition-colors"
                      data-testid={`episode-card-${episode.id}`}
                    >
                      <div className="flex flex-col md:flex-row gap-4 p-4">
                        <div className="relative w-full md:w-64 aspect-video bg-[#0A0A0A] rounded-md overflow-hidden flex-shrink-0">
                          {episode.still_url ? (
                            <img
                              src={episode.still_url}
                              alt={episode.title}
                              className="w-full h-full object-cover"
                            />
                          ) : series.backdrop_url ? (
                            <img
                              src={series.backdrop_url}
                              alt={episode.title}
                              className="w-full h-full object-cover opacity-40"
                            />
                          ) : null}

                          {episode.video_path ? (
                            <button
                              onClick={() => setPlaying(episode)}
                              className="absolute inset-0 flex items-center justify-center bg-black/40 hover:bg-black/60 transition-colors"
                              data-testid={`play-episode-${episode.id}`}
                            >
                              <div className="w-16 h-16 bg-[#F9182A] rounded-full flex items-center justify-center">
                                <Play size={28} fill="white" className="text-white ml-1" />
                              </div>
                            </button>
                          ) : (
                            <div className="absolute inset-0 flex items-center justify-center bg-black/40">
                              <span className="text-xs text-gray-400 uppercase tracking-widest">Video Yok</span>
                            </div>
                          )}
                        </div>

                        <div className="flex-1 min-w-0">
                          <div className="flex items-baseline gap-3 mb-2">
                            <span className="text-2xl font-bold text-gray-500">{episode.episode_number}.</span>
                            <h3 className="text-lg font-semibold text-white line-clamp-1">{episode.title}</h3>
                          </div>
                          {episode.air_date && (
                            <p className="text-xs text-gray-500 uppercase tracking-widest mb-2">
                              {new Date(episode.air_date).toLocaleDateString('tr-TR')}
                              {episode.runtime ? ` · ${episode.runtime} dk` : ''}
                            </p>
                          )}
                          <p className="text-sm text-gray-400 line-clamp-3">
                            {episode.overview || 'Bölüm açıklaması yok.'}
                          </p>
                        </div>
                      </div>
                    </div>
                  ))}
                </div>
              </>
            ) : (
              <div className="text-center py-20">
                <p className="text-gray-400 text-lg">Bu dizi için henüz bölüm eklenmemiş</p>
              </div>
            )}

            {series.genres && series.genres.length > 0 && (
              <div className="mt-12">
                <h3 className="text-2xl font-semibold text-white mb-4">Türler</h3>
                <div className="flex flex-wrap gap-2">
                  {series.genres.map((genre, index) => (
                    <span
                      key={index}
                      className="bg-[#141414] border border-white/10 px-4 py-2 rounded-full text-sm text-gray-300"
                    >
                      {genre}
                    </span>
                  ))}
                </div>
              </div>
            )}

            {series.cast && series.cast.length > 0 && (
              <div className="mt-8">
                <h3 className="text-2xl font-semibold text-white mb-4">Oyuncular</h3>
                <div className="flex flex-wrap gap-2">
                  {series.cast.map((actor, index) => (
                    <span
                      key={index}
                      className="bg-[#141414] border border-white/10 px-4 py-2 rounded-md text-sm text-gray-300"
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

export default SeriesDetailPage;
