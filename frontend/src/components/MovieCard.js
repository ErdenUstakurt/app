import { Play } from 'lucide-react';

function MovieCard({ movie, onClick }) {
  const posterUrl = movie.poster_url || 'https://via.placeholder.com/300x450/141414/666666?text=No+Poster';

  return (
    <div
      onClick={onClick}
      className="movie-card relative aspect-[2/3] bg-[#141414] border border-white/5 rounded-md overflow-hidden cursor-pointer group"
      data-testid={`movie-card-${movie.id}`}
    >
      <img
        src={posterUrl}
        alt={movie.title}
        className="w-full h-full object-cover"
        onError={(e) => {
          e.target.src = 'https://via.placeholder.com/300x450/141414/666666?text=No+Poster';
        }}
      />
      
      {/* Hover Overlay */}
      <div className="absolute inset-0 bg-black/70 opacity-0 group-hover:opacity-100 transition-opacity duration-300 flex flex-col items-center justify-center p-4 pointer-events-none">
        <div className="w-12 h-12 bg-[#F9182A] rounded-full flex items-center justify-center mb-3">
          <Play size={24} fill="white" className="text-white" />
        </div>
        <h3 className="text-white text-center font-semibold text-sm mb-2">{movie.title}</h3>
        {movie.rating && (
          <p className="text-[#F9182A] text-sm">★ {movie.rating.toFixed(1)}</p>
        )}
      </div>
    </div>
  );
}

export default MovieCard;
