import { useRef } from 'react';
import { ChevronLeft, ChevronRight, Play } from 'lucide-react';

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
        {/* Left scroll button */}
        <button
          onClick={() => scroll('left')}
          className="absolute left-0 top-0 bottom-0 z-10 w-12 md:w-16 bg-gradient-to-r from-[#0A0A0A] to-transparent opacity-0 group-hover/row:opacity-100 transition-opacity flex items-center justify-center"
          aria-label="Sola kaydır"
          data-testid={`scroll-left-${title.toLowerCase().replace(/\s+/g, '-')}`}
        >
          <ChevronLeft className="text-white" size={40} />
        </button>

        {/* Right scroll button */}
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
          {items.map((item) => {
            const movie = item.movie || item;
            const progress = item.progress;
            const posterUrl = movie.poster_url || 'https://via.placeholder.com/300x450/141414/666666?text=No+Poster';

            return (
              <div
                key={movie.id}
                onClick={() => onItemClick(movie)}
                className="relative flex-shrink-0 w-40 md:w-52 aspect-[2/3] bg-[#141414] border border-white/5 rounded-md overflow-hidden cursor-pointer group/card transition-transform hover:scale-105 hover:z-10"
                data-testid={`row-item-${movie.id}`}
              >
                <img
                  src={posterUrl}
                  alt={movie.title}
                  className="w-full h-full object-cover"
                  loading="lazy"
                  onError={(e) => {
                    e.target.src = 'https://via.placeholder.com/300x450/141414/666666?text=No+Poster';
                  }}
                />

                {/* Hover Overlay */}
                <div className="absolute inset-0 bg-black/70 opacity-0 group-hover/card:opacity-100 transition-opacity duration-300 flex flex-col items-center justify-center p-4 pointer-events-none">
                  <div className="w-12 h-12 bg-[#F9182A] rounded-full flex items-center justify-center mb-3">
                    <Play size={22} fill="white" className="text-white ml-0.5" />
                  </div>
                  <h3 className="text-white text-center font-semibold text-sm mb-1 line-clamp-2">{movie.title}</h3>
                  {movie.rating && (
                    <p className="text-[#F9182A] text-xs">★ {movie.rating.toFixed(1)}</p>
                  )}
                </div>

                {/* Progress Bar (for Continue Watching) */}
                {showProgress && progress !== undefined && progress > 0 && (
                  <div className="absolute bottom-0 left-0 right-0 h-1 bg-black/60">
                    <div
                      className="h-full bg-[#F9182A]"
                      style={{ width: `${Math.min(progress, 100)}%` }}
                    />
                  </div>
                )}
              </div>
            );
          })}
        </div>
      </div>
    </div>
  );
}

export default MovieRow;
