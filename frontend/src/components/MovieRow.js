import { useRef, useState, useEffect } from 'react';
import { ChevronLeft, ChevronRight, Play } from 'lucide-react';

function HoverCard({ item, showProgress, onItemClick }) {
  const movie = item.movie || item;
  const progress = item.progress;
  const posterUrl = movie.poster_url || 'https://via.placeholder.com/300x450/141414/666666?text=No+Poster';

  const [showTrailer, setShowTrailer] = useState(false);
  const hoverTimerRef = useRef(null);

  const handleMouseEnter = () => {
    if (!movie.trailer_key) return;
    hoverTimerRef.current = setTimeout(() => {
      setShowTrailer(true);
    }, 1500); // 1.5s hover delay (like Netflix)
  };

  const handleMouseLeave = () => {
    if (hoverTimerRef.current) {
      clearTimeout(hoverTimerRef.current);
      hoverTimerRef.current = null;
    }
    setShowTrailer(false);
  };

  useEffect(() => {
    return () => {
      if (hoverTimerRef.current) {
        clearTimeout(hoverTimerRef.current);
      }
    };
  }, []);

  return (
    <div
      onClick={() => onItemClick(movie)}
      onMouseEnter={handleMouseEnter}
      onMouseLeave={handleMouseLeave}
      className="relative flex-shrink-0 w-40 md:w-52 aspect-[2/3] bg-[#141414] border border-white/5 rounded-md overflow-hidden cursor-pointer group/card transition-transform hover:scale-105 hover:z-10"
      data-testid={`row-item-${movie.id}`}
    >
      {/* Poster or Trailer */}
      {showTrailer && movie.trailer_key ? (
        <div className="absolute inset-0 bg-black">
          <iframe
            src={`https://www.youtube.com/embed/${movie.trailer_key}?autoplay=1&mute=1&controls=0&loop=1&playlist=${movie.trailer_key}&modestbranding=1&rel=0&iv_load_policy=3`}
            title={movie.title}
            frameBorder="0"
            allow="autoplay; encrypted-media"
            className="w-full h-full pointer-events-none"
            style={{ transform: 'scale(1.4)' }}
          />
          {/* Bottom gradient with title */}
          <div className="absolute bottom-0 left-0 right-0 bg-gradient-to-t from-black via-black/70 to-transparent p-3">
            <h3 className="text-white text-xs font-semibold line-clamp-2">{movie.title}</h3>
            {movie.rating && (
              <p className="text-[#F9182A] text-xs mt-1">★ {movie.rating.toFixed(1)}</p>
            )}
          </div>
        </div>
      ) : (
        <>
          <img
            src={posterUrl}
            alt={movie.title}
            className="w-full h-full object-cover"
            loading="lazy"
            onError={(e) => {
              e.target.src = 'https://via.placeholder.com/300x450/141414/666666?text=No+Poster';
            }}
          />

          {/* Hover Overlay (only when not showing trailer) */}
          <div className="absolute inset-0 bg-black/70 opacity-0 group-hover/card:opacity-100 transition-opacity duration-300 flex flex-col items-center justify-center p-4 pointer-events-none">
            <div className="w-12 h-12 bg-[#F9182A] rounded-full flex items-center justify-center mb-3">
              <Play size={22} fill="white" className="text-white ml-0.5" />
            </div>
            <h3 className="text-white text-center font-semibold text-sm mb-1 line-clamp-2">{movie.title}</h3>
            {movie.rating && (
              <p className="text-[#F9182A] text-xs">★ {movie.rating.toFixed(1)}</p>
            )}
          </div>
        </>
      )}

      {/* Progress Bar (for Continue Watching) */}
      {showProgress && progress !== undefined && progress > 0 && (
        <div className="absolute bottom-0 left-0 right-0 h-1 bg-black/60 z-10">
          <div
            className="h-full bg-[#F9182A]"
            style={{ width: `${Math.min(progress, 100)}%` }}
          />
        </div>
      )}
    </div>
  );
}

function MovieRow({ title, items, onItemClick, showProgress = false }) {
  const scrollRef = useRef(null);

  const scroll = (direction) => {
    if (!scrollRef.current) return;
    const scrollAmount = scrollRef.current.clientWidth * 0.8;
    scrollRef.current.scrollBy({
      left: direction === 'left' ? -scrollAmount : scrollAmount,
      behavior: 'smooth'
    });
  };

  if (!items || items.length === 0) return null;

  return (
    <div className="mb-12 group/row" data-testid={`row-${title.toLowerCase().replace(/\s+/g, '-')}`}>
      <div className="px-4 md:px-12 mb-4">
        <h2 className="bebas-font text-2xl sm:text-3xl text-white tracking-wide">{title}</h2>
      </div>

      <div className="relative">
        <button
          onClick={() => scroll('left')}
          className="absolute left-0 top-0 bottom-0 z-10 w-12 md:w-16 bg-gradient-to-r from-[#0A0A0A] to-transparent opacity-0 group-hover/row:opacity-100 transition-opacity flex items-center justify-center"
          aria-label="Sola kaydır"
          data-testid={`scroll-left-${title.toLowerCase().replace(/\s+/g, '-')}`}
        >
          <ChevronLeft className="text-white" size={40} />
        </button>

        <button
          onClick={() => scroll('right')}
          className="absolute right-0 top-0 bottom-0 z-10 w-12 md:w-16 bg-gradient-to-l from-[#0A0A0A] to-transparent opacity-0 group-hover/row:opacity-100 transition-opacity flex items-center justify-center"
          aria-label="Sağa kaydır"
          data-testid={`scroll-right-${title.toLowerCase().replace(/\s+/g, '-')}`}
        >
          <ChevronRight className="text-white" size={40} />
        </button>

        <div
          ref={scrollRef}
          className="flex gap-3 md:gap-4 overflow-x-auto scrollbar-hide px-4 md:px-12 pb-2"
          style={{ scrollbarWidth: 'none', msOverflowStyle: 'none' }}
        >
          {items.map((item) => (
            <HoverCard
              key={(item.movie || item).id}
              item={item}
              showProgress={showProgress}
              onItemClick={onItemClick}
            />
          ))}
        </div>
      </div>
    </div>
  );
}

export default MovieRow;
