import { Play, Info } from 'lucide-react';
import { Button } from '@/components/ui/button';

function HeroSection({ movie, onPlay }) {
  const backdropUrl = movie.backdrop_url || movie.poster_url || 'https://images.pexels.com/photos/7672879/pexels-photo-7672879.jpeg';

  return (
    <div className="relative h-[80vh] w-full" data-testid="hero-section">
      <div
        className="absolute inset-0 bg-cover bg-center"
        style={{ backgroundImage: `url(${backdropUrl})` }}
      />
      <div className="absolute inset-0 hero-overlay" />
      
      <div className="absolute bottom-0 left-0 right-0 p-8 md:p-16 lg:p-24">
        <h1 className="bebas-font text-5xl sm:text-7xl lg:text-8xl text-white tracking-tight leading-none mb-4" data-testid="hero-title">
          {movie.title}
        </h1>
        
        <div className="flex items-center gap-4 mb-6">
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

        <p className="text-base text-gray-300 max-w-2xl mb-8 line-clamp-3" data-testid="hero-overview">
          {movie.overview || 'Açıklama mevcut değil.'}
        </p>

        <div className="flex gap-4">
          {movie.video_path ? (
            <Button
              onClick={onPlay}
              className="bg-[#F9182A] hover:bg-[#E50914] text-white px-8 py-6 text-lg font-semibold rounded-md"
              data-testid="hero-play-button"
            >
              <Play size={24} className="mr-2" fill="white" />
              İzle
            </Button>
          ) : (
            <Button
              onClick={onPlay}
              className="bg-[#F9182A] hover:bg-[#E50914] text-white px-8 py-6 text-lg font-semibold rounded-md"
              data-testid="hero-info-button"
            >
              <Info size={24} className="mr-2" />
              Detaylar
            </Button>
          )}
        </div>
      </div>
    </div>
  );
}

export default HeroSection;
