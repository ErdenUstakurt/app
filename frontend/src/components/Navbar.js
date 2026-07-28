import { Link, useNavigate } from 'react-router-dom';
import { Home, Heart, History, Settings, LogOut, Film, Tv } from 'lucide-react';
import {
  DropdownMenu,
  DropdownMenuContent,
  DropdownMenuItem,
  DropdownMenuSeparator,
  DropdownMenuTrigger,
} from '@/components/ui/dropdown-menu';

function Navbar({ user, setUser }) {
  const navigate = useNavigate();

  const handleLogout = () => {
    localStorage.removeItem('token');
    localStorage.removeItem('user');
    setUser(null);
    navigate('/login');
  };

  return (
    <nav className="fixed top-0 left-0 right-0 z-50 backdrop-blur-xl bg-[#0A0A0A]/70 border-b border-white/5" data-testid="navbar">
      <div className="px-4 md:px-12 py-4">
        <div className="flex items-center justify-between">
          <Link to="/" className="bebas-font text-3xl text-[#F9182A]" data-testid="navbar-logo">
            ErdenFlix
          </Link>

          <div className="flex items-center gap-6">
            <Link
              to="/"
              className="hidden md:flex items-center gap-2 text-gray-300 hover:text-white transition-colors"
              data-testid="navbar-home"
            >
              <Home size={20} />
              <span>Filmler</span>
            </Link>

            <Link
              to="/series"
              className="hidden md:flex items-center gap-2 text-gray-300 hover:text-white transition-colors"
              data-testid="navbar-series"
            >
              <Tv size={20} />
              <span>Diziler</span>
            </Link>

            <Link
              to="/favorites"
              className="hidden md:flex items-center gap-2 text-gray-300 hover:text-white transition-colors"
              data-testid="navbar-favorites"
            >
              <Heart size={20} />
              <span>Favorilerim</span>
            </Link>

            <Link
              to="/history"
              className="hidden md:flex items-center gap-2 text-gray-300 hover:text-white transition-colors"
              data-testid="navbar-history"
            >
              <History size={20} />
              <span>İzleme Geçmişi</span>
            </Link>

            {user?.role === 'admin' && (
              <Link
                to="/admin"
                className="hidden md:flex items-center gap-2 text-[#F9182A] hover:text-[#E50914] transition-colors font-semibold"
                data-testid="navbar-admin"
              >
                <Film size={20} />
                <span>Film Ekle</span>
              </Link>
            )}

            <DropdownMenu>
              <DropdownMenuTrigger className="flex items-center gap-2" data-testid="navbar-profile-menu">
                <div className="w-10 h-10 rounded-full bg-[#F9182A] flex items-center justify-center text-white font-semibold">
                  {user?.name?.charAt(0).toUpperCase()}
                </div>
              </DropdownMenuTrigger>
              <DropdownMenuContent className="bg-[#141414] border border-white/10 text-white w-48">
                <div className="px-3 py-2">
                  <p className="font-semibold">{user?.name}</p>
                  <p className="text-sm text-gray-400">{user?.email}</p>
                </div>
                <DropdownMenuSeparator className="bg-white/10" />
                
                <div className="md:hidden">
                  <DropdownMenuItem
                    onClick={() => navigate('/')}
                    className="hover:bg-[#1F1F1F] cursor-pointer"
                    data-testid="dropdown-home"
                  >
                    <Home size={16} className="mr-2" />
                    Filmler
                  </DropdownMenuItem>
                  <DropdownMenuItem
                    onClick={() => navigate('/series')}
                    className="hover:bg-[#1F1F1F] cursor-pointer"
                    data-testid="dropdown-series"
                  >
                    <Tv size={16} className="mr-2" />
                    Diziler
                  </DropdownMenuItem>
                  <DropdownMenuItem
                    onClick={() => navigate('/favorites')}
                    className="hover:bg-[#1F1F1F] cursor-pointer"
                    data-testid="dropdown-favorites"
                  >
                    <Heart size={16} className="mr-2" />
                    Favorilerim
                  </DropdownMenuItem>
                  <DropdownMenuItem
                    onClick={() => navigate('/history')}
                    className="hover:bg-[#1F1F1F] cursor-pointer"
                    data-testid="dropdown-history"
                  >
                    <History size={16} className="mr-2" />
                    İzleme Geçmişi
                  </DropdownMenuItem>
                  {user?.role === 'admin' && (
                    <DropdownMenuItem
                      onClick={() => navigate('/admin')}
                      className="hover:bg-[#1F1F1F] cursor-pointer text-[#F9182A]"
                      data-testid="dropdown-admin"
                    >
                      <Film size={16} className="mr-2" />
                      Film Ekle
                    </DropdownMenuItem>
                  )}
                  <DropdownMenuSeparator className="bg-white/10" />
                </div>

                <DropdownMenuItem
                  onClick={handleLogout}
                  className="hover:bg-[#1F1F1F] cursor-pointer text-red-400"
                  data-testid="dropdown-logout"
                >
                  <LogOut size={16} className="mr-2" />
                  Çıkış Yap
                </DropdownMenuItem>
              </DropdownMenuContent>
            </DropdownMenu>
          </div>
        </div>
      </div>
    </nav>
  );
}

export default Navbar;
