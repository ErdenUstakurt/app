import { useState } from 'react';
import axios from 'axios';
import { toast } from 'sonner';
import Navbar from '@/components/Navbar';
import TmdbImportPanel from '@/components/TmdbImportPanel';
import BulkUploader from '@/components/BulkUploader';
import EpisodeBulkUploader from '@/components/EpisodeBulkUploader';
import { Button } from '@/components/ui/button';
import { Input } from '@/components/ui/input';
import { Label } from '@/components/ui/label';
import { Textarea } from '@/components/ui/textarea';
import { Upload } from 'lucide-react';

const BACKEND_URL = process.env.REACT_APP_BACKEND_URL;
const API = `${BACKEND_URL}/api`;

function AdminPage({ user, setUser }) {
  const [formData, setFormData] = useState({
    title: '',
    overview: '',
    genres: '',
    release_date: '',
    rating: '',
    duration: '',
    cast: '',
    poster_url: '',
    backdrop_url: ''
  });
  const [videoFile, setVideoFile] = useState(null);
  const [uploading, setUploading] = useState(false);

  const handleInputChange = (e) => {
    const { name, value } = e.target;
    setFormData(prev => ({ ...prev, [name]: value }));
  };

  const handleSubmit = async (e) => {
    e.preventDefault();
    setUploading(true);

    try {
      const token = localStorage.getItem('token');
      
      // Create movie
      const movieData = {
        title: formData.title,
        overview: formData.overview,
        genres: formData.genres.split(',').map(g => g.trim()).filter(g => g),
        release_date: formData.release_date || null,
        rating: formData.rating ? parseFloat(formData.rating) : null,
        duration: formData.duration ? parseInt(formData.duration) : null,
        cast: formData.cast.split(',').map(c => c.trim()).filter(c => c),
        poster_url: formData.poster_url || null,
        backdrop_url: formData.backdrop_url || null
      };

      const movieResponse = await axios.post(`${API}/movies`, movieData, {
        headers: { Authorization: `Bearer ${token}` }
      });

      const movieId = movieResponse.data.id;

      // Upload video if provided
      if (videoFile) {
        const formDataVideo = new FormData();
        formDataVideo.append('file', videoFile);

        await axios.post(`${API}/movies/${movieId}/upload-video`, formDataVideo, {
          headers: {
            Authorization: `Bearer ${token}`,
            'Content-Type': 'multipart/form-data'
          }
        });
      }

      toast.success('Film başarıyla eklendi!');
      
      // Reset form
      setFormData({
        title: '',
        overview: '',
        genres: '',
        release_date: '',
        rating: '',
        duration: '',
        cast: '',
        poster_url: '',
        backdrop_url: ''
      });
      setVideoFile(null);
      
    } catch (error) {
      toast.error(error.response?.data?.detail || 'Film eklenirken hata oluştu');
    } finally {
      setUploading(false);
    }
  };

  return (
    <div className="min-h-screen bg-[#0A0A0A]" data-testid="admin-page">
      <Navbar user={user} setUser={setUser} />
      
      <div className="px-4 md:px-12 py-24 max-w-4xl mx-auto">
        <h1 className="bebas-font text-4xl sm:text-5xl text-white mb-8" data-testid="admin-title">
          Admin Panel
        </h1>

        {/* TMDb Import Panel */}
        <TmdbImportPanel />

        {/* Bulk Video Uploader */}
        <BulkUploader />

        {/* Episode Bulk Uploader */}
        <EpisodeBulkUploader />

        <h2 className="bebas-font text-3xl text-white mb-6">Manuel Film Ekle</h2>

        <div className="bg-[#141414] border border-white/5 rounded-md p-8">
          <form onSubmit={handleSubmit} className="space-y-6" data-testid="admin-form">
            <div>
              <Label htmlFor="title" className="text-gray-300">Film Adı *</Label>
              <Input
                id="title"
                name="title"
                type="text"
                value={formData.title}
                onChange={handleInputChange}
                className="bg-[#0A0A0A] border-white/10 text-white mt-2"
                required
                data-testid="admin-title-input"
              />
            </div>

            <div>
              <Label htmlFor="overview" className="text-gray-300">Açıklama</Label>
              <Textarea
                id="overview"
                name="overview"
                value={formData.overview}
                onChange={handleInputChange}
                className="bg-[#0A0A0A] border-white/10 text-white mt-2 min-h-24"
                data-testid="admin-overview-input"
              />
            </div>

            <div className="grid grid-cols-1 md:grid-cols-2 gap-6">
              <div>
                <Label htmlFor="genres" className="text-gray-300">Türler (virgülle ayırın)</Label>
                <Input
                  id="genres"
                  name="genres"
                  type="text"
                  value={formData.genres}
                  onChange={handleInputChange}
                  placeholder="Aksiyon, Komedi, Dram"
                  className="bg-[#0A0A0A] border-white/10 text-white mt-2"
                  data-testid="admin-genres-input"
                />
              </div>

              <div>
                <Label htmlFor="release_date" className="text-gray-300">Çıkış Tarihi</Label>
                <Input
                  id="release_date"
                  name="release_date"
                  type="date"
                  value={formData.release_date}
                  onChange={handleInputChange}
                  className="bg-[#0A0A0A] border-white/10 text-white mt-2"
                  data-testid="admin-date-input"
                />
              </div>
            </div>

            <div className="grid grid-cols-1 md:grid-cols-2 gap-6">
              <div>
                <Label htmlFor="rating" className="text-gray-300">Puan (0-10)</Label>
                <Input
                  id="rating"
                  name="rating"
                  type="number"
                  step="0.1"
                  min="0"
                  max="10"
                  value={formData.rating}
                  onChange={handleInputChange}
                  className="bg-[#0A0A0A] border-white/10 text-white mt-2"
                  data-testid="admin-rating-input"
                />
              </div>

              <div>
                <Label htmlFor="duration" className="text-gray-300">Süre (dakika)</Label>
                <Input
                  id="duration"
                  name="duration"
                  type="number"
                  value={formData.duration}
                  onChange={handleInputChange}
                  className="bg-[#0A0A0A] border-white/10 text-white mt-2"
                  data-testid="admin-duration-input"
                />
              </div>
            </div>

            <div>
              <Label htmlFor="cast" className="text-gray-300">Oyuncular (virgülle ayırın)</Label>
              <Input
                id="cast"
                name="cast"
                type="text"
                value={formData.cast}
                onChange={handleInputChange}
                placeholder="Tom Hanks, Brad Pitt, Morgan Freeman"
                className="bg-[#0A0A0A] border-white/10 text-white mt-2"
                data-testid="admin-cast-input"
              />
            </div>

            <div>
              <Label htmlFor="poster_url" className="text-gray-300">Poster URL</Label>
              <Input
                id="poster_url"
                name="poster_url"
                type="url"
                value={formData.poster_url}
                onChange={handleInputChange}
                placeholder="https://image.tmdb.org/t/p/w500/..."
                className="bg-[#0A0A0A] border-white/10 text-white mt-2"
                data-testid="admin-poster-input"
              />
            </div>

            <div>
              <Label htmlFor="backdrop_url" className="text-gray-300">Backdrop URL</Label>
              <Input
                id="backdrop_url"
                name="backdrop_url"
                type="url"
                value={formData.backdrop_url}
                onChange={handleInputChange}
                placeholder="https://image.tmdb.org/t/p/w1280/..."
                className="bg-[#0A0A0A] border-white/10 text-white mt-2"
                data-testid="admin-backdrop-input"
              />
            </div>

            <div>
              <Label htmlFor="video" className="text-gray-300">Video Dosyası (Opsiyonel)</Label>
              <div className="mt-2 flex items-center gap-4">
                <label
                  htmlFor="video"
                  className="flex items-center gap-2 px-6 py-3 bg-[#141414] hover:bg-[#1F1F1F] border border-white/10 rounded-md cursor-pointer transition-colors"
                >
                  <Upload size={20} className="text-gray-300" />
                  <span className="text-gray-300">
                    {videoFile ? videoFile.name : 'Video Seç'}
                  </span>
                </label>
                <input
                  id="video"
                  type="file"
                  accept="video/*"
                  onChange={(e) => setVideoFile(e.target.files[0])}
                  className="hidden"
                  data-testid="admin-video-input"
                />
              </div>
              {videoFile && (
                <p className="text-sm text-gray-400 mt-2">
                  Seçilen: {videoFile.name} ({(videoFile.size / 1024 / 1024).toFixed(2)} MB)
                </p>
              )}
            </div>

            <Button
              type="submit"
              disabled={uploading || !formData.title}
              className="w-full bg-[#F9182A] hover:bg-[#E50914] text-white font-semibold rounded-md h-12"
              data-testid="admin-submit-button"
            >
              {uploading ? 'Yükleniyor...' : 'Film Ekle'}
            </Button>
          </form>
        </div>
      </div>
    </div>
  );
}

export default AdminPage;
