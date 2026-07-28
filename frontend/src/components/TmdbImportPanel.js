import { useState, useEffect } from 'react';
import axios from 'axios';
import { toast } from 'sonner';
import { Button } from '@/components/ui/button';
import { Download, Sparkles, Info } from 'lucide-react';
import {
  Select,
  SelectContent,
  SelectItem,
  SelectTrigger,
  SelectValue,
} from '@/components/ui/select';

const BACKEND_URL = process.env.REACT_APP_BACKEND_URL;
const API = `${BACKEND_URL}/api`;

const CATEGORIES = [
  { value: 'popular', label: 'Popüler Filmler' },
  { value: 'top_rated', label: 'En Yüksek Puanlı' },
  { value: 'now_playing', label: 'Şu An Vizyonda' },
  { value: 'upcoming', label: 'Yakında Gelecek' },
  { value: 'trending', label: 'Trend Filmler (Bu Hafta)' },
];

const TV_CATEGORIES = [
  { value: 'popular', label: 'Popüler Diziler' },
  { value: 'top_rated', label: 'En Yüksek Puanlı Diziler' },
  { value: 'on_the_air', label: 'Yayında Olan Diziler' },
  { value: 'airing_today', label: 'Bugün Yayınlanan' },
];

const GENRES = [
  { id: 28, name: 'Aksiyon' },
  { id: 12, name: 'Macera' },
  { id: 16, name: 'Animasyon' },
  { id: 35, name: 'Komedi' },
  { id: 80, name: 'Suç' },
  { id: 99, name: 'Belgesel' },
  { id: 18, name: 'Dram' },
  { id: 10751, name: 'Aile' },
  { id: 14, name: 'Fantezi' },
  { id: 36, name: 'Tarih' },
  { id: 27, name: 'Korku' },
  { id: 10402, name: 'Müzik' },
  { id: 9648, name: 'Gizem' },
  { id: 10749, name: 'Romantik' },
  { id: 878, name: 'Bilim Kurgu' },
  { id: 53, name: 'Gerilim' },
  { id: 10752, name: 'Savaş' },
  { id: 37, name: 'Western' },
];

const PAGE_OPTIONS = [
  { value: '1', label: '1 sayfa (~20 film)' },
  { value: '5', label: '5 sayfa (~100 film)' },
  { value: '10', label: '10 sayfa (~200 film)' },
  { value: '25', label: '25 sayfa (~500 film)' },
  { value: '50', label: '50 sayfa (~1000 film)' },
];

function TmdbImportPanel() {
  const [category, setCategory] = useState('popular');
  const [pages, setPages] = useState('5');
  const [genreId, setGenreId] = useState('28');
  const [genrePages, setGenrePages] = useState('5');
  const [tvCategory, setTvCategory] = useState('popular');
  const [tvPages, setTvPages] = useState('1');
  const [fetchEpisodes, setFetchEpisodes] = useState('true');
  const [importing, setImporting] = useState(false);
  const [status, setStatus] = useState(null);

  useEffect(() => {
    fetchStatus();
  }, []);

  const fetchStatus = async () => {
    try {
      const token = localStorage.getItem('token');
      const response = await axios.get(`${API}/admin/tmdb/status`, {
        headers: { Authorization: `Bearer ${token}` }
      });
      setStatus(response.data);
    } catch (error) {
      console.error('Status fetch failed');
    }
  };

  const handleImport = async () => {
    setImporting(true);
    try {
      const token = localStorage.getItem('token');
      const response = await axios.post(
        `${API}/admin/tmdb/import?category=${category}&pages=${pages}`,
        {},
        { headers: { Authorization: `Bearer ${token}` } }
      );
      toast.success(`${response.data.imported} film içe aktarıldı! (${response.data.skipped_duplicates} zaten mevcut)`);
      fetchStatus();
    } catch (error) {
      toast.error(error.response?.data?.detail || 'İçe aktarma başarısız');
    } finally {
      setImporting(false);
    }
  };

  const handleGenreImport = async () => {
    setImporting(true);
    try {
      const token = localStorage.getItem('token');
      const response = await axios.post(
        `${API}/admin/tmdb/import-by-genre?genre_id=${genreId}&pages=${genrePages}`,
        {},
        { headers: { Authorization: `Bearer ${token}` } }
      );
      toast.success(`${response.data.imported} film içe aktarıldı! (${response.data.skipped_duplicates} zaten mevcut)`);
      fetchStatus();
    } catch (error) {
      toast.error(error.response?.data?.detail || 'İçe aktarma başarısız');
    } finally {
      setImporting(false);
    }
  };

  const handleTvImport = async () => {
    setImporting(true);
    try {
      const token = localStorage.getItem('token');
      const response = await axios.post(
        `${API}/admin/tmdb/import-tv?category=${tvCategory}&pages=${tvPages}&fetch_episodes=${fetchEpisodes}`,
        {},
        {
          headers: { Authorization: `Bearer ${token}` },
          timeout: 300000
        }
      );
      toast.success(
        `${response.data.imported} dizi ve ${response.data.episodes_added} bölüm içe aktarıldı! (${response.data.skipped_duplicates} zaten mevcut)`,
        { duration: 6000 }
      );
      fetchStatus();
    } catch (error) {
      toast.error(error.response?.data?.detail || 'İçe aktarma başarısız');
    } finally {
      setImporting(false);
    }
  };

  return (
    <div className="bg-[#141414] border border-white/5 rounded-md p-8 mb-8" data-testid="tmdb-import-panel">
      <div className="flex items-center gap-3 mb-6">
        <Sparkles className="text-[#F9182A]" size={28} />
        <h2 className="bebas-font text-3xl text-white">TMDb Otomatik İçe Aktarma</h2>
      </div>

      {/* Status */}
      {status && (
        <div className={`rounded-md p-4 mb-6 border ${status.tmdb_configured ? 'bg-green-950/30 border-green-800' : 'bg-yellow-950/30 border-yellow-800'}`}>
          <div className="flex items-start gap-3">
            <Info size={20} className={status.tmdb_configured ? 'text-green-500' : 'text-yellow-500'} />
            <div className="flex-1">
              {status.tmdb_configured ? (
                <>
                  <p className="text-green-400 font-semibold">TMDb API bağlı ✓</p>
                  <p className="text-gray-400 text-sm mt-1">
                    Toplam film: <span className="text-white font-semibold">{status.total_movies}</span> | 
                    TMDb film: <span className="text-white font-semibold">{status.tmdb_imported}</span>
                  </p>
                  <p className="text-gray-400 text-sm mt-1">
                    Toplam dizi: <span className="text-white font-semibold">{status.total_series || 0}</span> | 
                    Toplam bölüm: <span className="text-white font-semibold">{status.total_episodes || 0}</span>
                  </p>
                </>
              ) : (
                <>
                  <p className="text-yellow-400 font-semibold">TMDb API Key gerekli</p>
                  <p className="text-gray-400 text-sm mt-2">
                    Ücretsiz TMDb API key almak için:
                  </p>
                  <ol className="text-gray-400 text-sm mt-2 ml-4 list-decimal space-y-1">
                    <li>
                      <a href="https://www.themoviedb.org/signup" target="_blank" rel="noopener noreferrer" className="text-[#F9182A] hover:underline">
                        themoviedb.org/signup
                      </a> adresinden ücretsiz hesap oluşturun
                    </li>
                    <li>
                      <a href="https://www.themoviedb.org/settings/api" target="_blank" rel="noopener noreferrer" className="text-[#F9182A] hover:underline">
                        Settings → API
                      </a> sayfasından API Key isteyin
                    </li>
                    <li>
                      Key'i <code className="bg-[#0A0A0A] px-2 py-1 rounded text-white">backend/.env</code> dosyasındaki 
                      <code className="bg-[#0A0A0A] px-2 py-1 rounded text-white mx-1">TMDB_API_KEY=</code> alanına yapıştırın
                    </li>
                    <li>Backend'i yeniden başlatın: <code className="bg-[#0A0A0A] px-2 py-1 rounded text-white">sudo supervisorctl restart backend</code></li>
                  </ol>
                </>
              )}
            </div>
          </div>
        </div>
      )}

      {/* Category Import */}
      <div className="mb-8 pb-8 border-b border-white/5">
        <h3 className="text-lg font-semibold text-white mb-4">Kategoriye Göre İçe Aktar</h3>
        <div className="grid grid-cols-1 md:grid-cols-3 gap-4">
          <div>
            <label className="text-sm text-gray-400 mb-2 block">Kategori</label>
            <Select value={category} onValueChange={setCategory}>
              <SelectTrigger className="bg-[#0A0A0A] border-white/10 text-white" data-testid="import-category-select">
                <SelectValue />
              </SelectTrigger>
              <SelectContent className="bg-[#141414] border-white/10 text-white">
                {CATEGORIES.map((c) => (
                  <SelectItem key={c.value} value={c.value} className="hover:bg-[#1F1F1F]">
                    {c.label}
                  </SelectItem>
                ))}
              </SelectContent>
            </Select>
          </div>

          <div>
            <label className="text-sm text-gray-400 mb-2 block">Sayfa Sayısı</label>
            <Select value={pages} onValueChange={setPages}>
              <SelectTrigger className="bg-[#0A0A0A] border-white/10 text-white" data-testid="import-pages-select">
                <SelectValue />
              </SelectTrigger>
              <SelectContent className="bg-[#141414] border-white/10 text-white">
                {PAGE_OPTIONS.map((p) => (
                  <SelectItem key={p.value} value={p.value} className="hover:bg-[#1F1F1F]">
                    {p.label}
                  </SelectItem>
                ))}
              </SelectContent>
            </Select>
          </div>

          <div className="flex items-end">
            <Button
              onClick={handleImport}
              disabled={importing || !status?.tmdb_configured}
              className="w-full bg-[#F9182A] hover:bg-[#E50914] text-white font-semibold rounded-md h-10"
              data-testid="import-category-button"
            >
              <Download size={18} className="mr-2" />
              {importing ? 'İçe Aktarılıyor...' : 'İçe Aktar'}
            </Button>
          </div>
        </div>
      </div>

      {/* Genre Import */}
      <div>
        <h3 className="text-lg font-semibold text-white mb-4">Türe Göre İçe Aktar</h3>
        <div className="grid grid-cols-1 md:grid-cols-3 gap-4">
          <div>
            <label className="text-sm text-gray-400 mb-2 block">Tür</label>
            <Select value={genreId} onValueChange={setGenreId}>
              <SelectTrigger className="bg-[#0A0A0A] border-white/10 text-white" data-testid="import-genre-select">
                <SelectValue />
              </SelectTrigger>
              <SelectContent className="bg-[#141414] border-white/10 text-white max-h-60">
                {GENRES.map((g) => (
                  <SelectItem key={g.id} value={String(g.id)} className="hover:bg-[#1F1F1F]">
                    {g.name}
                  </SelectItem>
                ))}
              </SelectContent>
            </Select>
          </div>

          <div>
            <label className="text-sm text-gray-400 mb-2 block">Sayfa Sayısı</label>
            <Select value={genrePages} onValueChange={setGenrePages}>
              <SelectTrigger className="bg-[#0A0A0A] border-white/10 text-white" data-testid="import-genre-pages-select">
                <SelectValue />
              </SelectTrigger>
              <SelectContent className="bg-[#141414] border-white/10 text-white">
                {PAGE_OPTIONS.map((p) => (
                  <SelectItem key={p.value} value={p.value} className="hover:bg-[#1F1F1F]">
                    {p.label}
                  </SelectItem>
                ))}
              </SelectContent>
            </Select>
          </div>

          <div className="flex items-end">
            <Button
              onClick={handleGenreImport}
              disabled={importing || !status?.tmdb_configured}
              className="w-full bg-[#F9182A] hover:bg-[#E50914] text-white font-semibold rounded-md h-10"
              data-testid="import-genre-button"
            >
              <Download size={18} className="mr-2" />
              {importing ? 'İçe Aktarılıyor...' : 'İçe Aktar'}
            </Button>
          </div>
        </div>
      </div>

      <p className="text-sm text-gray-500 mt-6">
        <Info size={14} className="inline mr-1" />
        İçe aktarılan filmler otomatik olarak poster, açıklama, tür ve puan bilgileriyle veritabanına eklenir. 
        Aynı film tekrar eklenmez (TMDb ID kontrolü).
      </p>

      {/* TV Series Import */}
      <div className="mt-8 pt-8 border-t border-white/5">
        <h3 className="text-lg font-semibold text-white mb-4">TV Dizisi İçe Aktar</h3>
        <div className="grid grid-cols-1 md:grid-cols-4 gap-4">
          <div>
            <label className="text-sm text-gray-400 mb-2 block">Kategori</label>
            <Select value={tvCategory} onValueChange={setTvCategory}>
              <SelectTrigger className="bg-[#0A0A0A] border-white/10 text-white" data-testid="import-tv-category-select">
                <SelectValue />
              </SelectTrigger>
              <SelectContent className="bg-[#141414] border-white/10 text-white">
                {TV_CATEGORIES.map((c) => (
                  <SelectItem key={c.value} value={c.value} className="hover:bg-[#1F1F1F]">
                    {c.label}
                  </SelectItem>
                ))}
              </SelectContent>
            </Select>
          </div>

          <div>
            <label className="text-sm text-gray-400 mb-2 block">Sayfa</label>
            <Select value={tvPages} onValueChange={setTvPages}>
              <SelectTrigger className="bg-[#0A0A0A] border-white/10 text-white" data-testid="import-tv-pages-select">
                <SelectValue />
              </SelectTrigger>
              <SelectContent className="bg-[#141414] border-white/10 text-white">
                <SelectItem value="1" className="hover:bg-[#1F1F1F]">1 sayfa (~20 dizi)</SelectItem>
                <SelectItem value="2" className="hover:bg-[#1F1F1F]">2 sayfa (~40 dizi)</SelectItem>
                <SelectItem value="5" className="hover:bg-[#1F1F1F]">5 sayfa (~100 dizi)</SelectItem>
                <SelectItem value="10" className="hover:bg-[#1F1F1F]">10 sayfa (~200 dizi)</SelectItem>
              </SelectContent>
            </Select>
          </div>

          <div>
            <label className="text-sm text-gray-400 mb-2 block">Bölümler</label>
            <Select value={fetchEpisodes} onValueChange={setFetchEpisodes}>
              <SelectTrigger className="bg-[#0A0A0A] border-white/10 text-white" data-testid="import-tv-episodes-select">
                <SelectValue />
              </SelectTrigger>
              <SelectContent className="bg-[#141414] border-white/10 text-white">
                <SelectItem value="true" className="hover:bg-[#1F1F1F]">Bölümlerle (yavaş)</SelectItem>
                <SelectItem value="false" className="hover:bg-[#1F1F1F]">Sadece diziler (hızlı)</SelectItem>
              </SelectContent>
            </Select>
          </div>

          <div className="flex items-end">
            <Button
              onClick={handleTvImport}
              disabled={importing || !status?.tmdb_configured}
              className="w-full bg-[#F9182A] hover:bg-[#E50914] text-white font-semibold rounded-md h-10"
              data-testid="import-tv-button"
            >
              <Download size={18} className="mr-2" />
              {importing ? 'Aktarılıyor...' : 'Dizi Aktar'}
            </Button>
          </div>
        </div>
        <p className="text-sm text-gray-500 mt-4">
          <Info size={14} className="inline mr-1" />
          TV dizileri sezon ve bölüm bilgileriyle birlikte içe aktarılır. Bölümlerle içe aktarma her sezon için TMDb'den ekstra istek yapar, bu yüzden daha yavaştır (dizi başına ~5-10 saniye).
        </p>
      </div>
    </div>
  );
}

export default TmdbImportPanel;
