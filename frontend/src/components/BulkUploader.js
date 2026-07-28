import { useState } from 'react';
import axios from 'axios';
import { toast } from 'sonner';
import { Button } from '@/components/ui/button';
import { Upload, CheckCircle2, XCircle, Loader2, FileVideo, Info } from 'lucide-react';

const BACKEND_URL = process.env.REACT_APP_BACKEND_URL;
const API = `${BACKEND_URL}/api`;

const STATUS = {
  PENDING: 'pending',
  MATCHING: 'matching',
  MATCHED: 'matched',
  NO_MATCH: 'no_match',
  UPLOADING: 'uploading',
  UPLOADED: 'uploaded',
  ERROR: 'error',
  SKIPPED: 'skipped'
};

function BulkUploader() {
  const [items, setItems] = useState([]);
  const [processing, setProcessing] = useState(false);

  const handleFilesSelected = async (e) => {
    const files = Array.from(e.target.files || []).filter(f =>
      f.type.startsWith('video/') || /\.(mp4|mkv|avi|mov|webm|m4v)$/i.test(f.name)
    );

    if (files.length === 0) {
      toast.error('Video dosyası seçilmedi');
      return;
    }

    const newItems = files.map(f => ({
      id: `${f.name}-${f.size}-${Date.now()}-${Math.random()}`,
      file: f,
      filename: f.name,
      size: f.size,
      status: STATUS.PENDING,
      match: null,
      progress: 0,
      error: null
    }));

    setItems(newItems);
  };

  const processItem = async (item, token) => {
    // Step 1: Match
    setItems(prev => prev.map(it => it.id === item.id ? { ...it, status: STATUS.MATCHING } : it));

    try {
      const matchRes = await axios.get(`${API}/admin/movies/match`, {
        params: { filename: item.filename },
        headers: { Authorization: `Bearer ${token}` }
      });

      if (!matchRes.data.matched) {
        setItems(prev => prev.map(it => it.id === item.id ? {
          ...it,
          status: STATUS.NO_MATCH,
          match: matchRes.data
        } : it));
        return;
      }

      const match = matchRes.data;

      if (match.already_uploaded) {
        setItems(prev => prev.map(it => it.id === item.id ? {
          ...it,
          status: STATUS.SKIPPED,
          match
        } : it));
        return;
      }

      // Step 2: Upload
      setItems(prev => prev.map(it => it.id === item.id ? {
        ...it,
        status: STATUS.UPLOADING,
        match
      } : it));

      const formData = new FormData();
      formData.append('file', item.file);

      await axios.post(`${API}/movies/${match.movie_id}/upload-video`, formData, {
        headers: {
          Authorization: `Bearer ${token}`,
          'Content-Type': 'multipart/form-data'
        },
        timeout: 30 * 60 * 1000,
        onUploadProgress: (e) => {
          if (e.total) {
            const progress = Math.round((e.loaded / e.total) * 100);
            setItems(prev => prev.map(it => it.id === item.id ? { ...it, progress } : it));
          }
        }
      });

      setItems(prev => prev.map(it => it.id === item.id ? {
        ...it,
        status: STATUS.UPLOADED,
        progress: 100
      } : it));
    } catch (error) {
      setItems(prev => prev.map(it => it.id === item.id ? {
        ...it,
        status: STATUS.ERROR,
        error: error.response?.data?.detail || error.message
      } : it));
    }
  };

  const handleStart = async () => {
    setProcessing(true);
    const token = localStorage.getItem('token');

    // Process serially to avoid overwhelming the backend/storage
    for (const item of items) {
      if (item.status === STATUS.PENDING) {
        await processItem(item, token);
      }
    }

    setProcessing(false);

    const uploaded = items.filter(i => i.status === STATUS.UPLOADED).length;
    const noMatch = items.filter(i => i.status === STATUS.NO_MATCH).length;
    if (uploaded > 0) {
      toast.success(`${uploaded} video başarıyla yüklendi!`);
    }
    if (noMatch > 0) {
      toast.info(`${noMatch} dosya için film bulunamadı`);
    }
  };

  const handleClear = () => {
    if (processing) return;
    setItems([]);
  };

  const totalSize = items.reduce((sum, i) => sum + i.size, 0);
  const uploadedCount = items.filter(i => i.status === STATUS.UPLOADED).length;
  const errorCount = items.filter(i => i.status === STATUS.ERROR || i.status === STATUS.NO_MATCH).length;

  const formatSize = (bytes) => {
    if (bytes < 1024 * 1024) return `${(bytes / 1024).toFixed(1)} KB`;
    if (bytes < 1024 * 1024 * 1024) return `${(bytes / 1024 / 1024).toFixed(1)} MB`;
    return `${(bytes / 1024 / 1024 / 1024).toFixed(2)} GB`;
  };

  const StatusBadge = ({ item }) => {
    switch (item.status) {
      case STATUS.PENDING:
        return <span className="text-xs text-gray-500 uppercase tracking-widest">Bekliyor</span>;
      case STATUS.MATCHING:
        return <span className="flex items-center gap-1 text-xs text-blue-400"><Loader2 size={12} className="animate-spin" />Eşleştiriliyor</span>;
      case STATUS.MATCHED:
        return <span className="text-xs text-blue-400">Eşleşti</span>;
      case STATUS.NO_MATCH:
        return <span className="flex items-center gap-1 text-xs text-yellow-500"><XCircle size={12} />Film bulunamadı</span>;
      case STATUS.UPLOADING:
        return <span className="flex items-center gap-1 text-xs text-blue-400"><Loader2 size={12} className="animate-spin" />Yükleniyor %{item.progress}</span>;
      case STATUS.UPLOADED:
        return <span className="flex items-center gap-1 text-xs text-green-400"><CheckCircle2 size={12} />Yüklendi</span>;
      case STATUS.SKIPPED:
        return <span className="text-xs text-gray-500">Zaten yüklenmiş</span>;
      case STATUS.ERROR:
        return <span className="flex items-center gap-1 text-xs text-red-400"><XCircle size={12} />Hata</span>;
      default:
        return null;
    }
  };

  return (
    <div className="bg-[#141414] border border-white/5 rounded-md p-8 mb-8" data-testid="bulk-uploader">
      <div className="flex items-center gap-3 mb-6">
        <FileVideo className="text-[#F9182A]" size={28} />
        <h2 className="bebas-font text-3xl text-white">Toplu MP4 Yükleyici</h2>
      </div>

      <div className="bg-blue-950/20 border border-blue-800/40 rounded-md p-4 mb-6">
        <div className="flex items-start gap-3">
          <Info size={18} className="text-blue-400 flex-shrink-0 mt-0.5" />
          <div className="text-sm text-gray-300 space-y-1">
            <p>Klasördeki tüm MP4 dosyalarını bir seferde seçin. Dosya adları TMDb'deki film başlıklarıyla otomatik eşleştirilir.</p>
            <p className="text-gray-400">
              Örnek dosya adları: <code className="bg-black/50 px-2 py-0.5 rounded text-white">Inception.mp4</code>, 
              <code className="bg-black/50 px-2 py-0.5 rounded text-white ml-1">Matrix.mp4</code>, 
              <code className="bg-black/50 px-2 py-0.5 rounded text-white ml-1">Joker (2019).mkv</code>
            </p>
          </div>
        </div>
      </div>

      {items.length === 0 ? (
        <label
          htmlFor="bulk-video-input"
          className="flex flex-col items-center justify-center gap-3 py-16 border-2 border-dashed border-white/10 hover:border-[#F9182A]/50 rounded-md cursor-pointer transition-colors"
          data-testid="bulk-drop-area"
        >
          <Upload size={48} className="text-gray-500" />
          <p className="text-white font-medium">Video dosyalarını seçin</p>
          <p className="text-sm text-gray-500">MP4, MKV, AVI, MOV, WebM · birden fazla dosya seçebilirsiniz</p>
          <input
            id="bulk-video-input"
            type="file"
            accept="video/*,.mp4,.mkv,.avi,.mov,.webm,.m4v"
            multiple
            onChange={handleFilesSelected}
            className="hidden"
            data-testid="bulk-file-input"
          />
        </label>
      ) : (
        <>
          <div className="flex items-center justify-between mb-4">
            <div>
              <p className="text-white font-medium">
                {items.length} dosya · {formatSize(totalSize)}
              </p>
              {(uploadedCount > 0 || errorCount > 0) && (
                <p className="text-sm text-gray-400 mt-1">
                  {uploadedCount > 0 && <span className="text-green-400">{uploadedCount} yüklendi </span>}
                  {errorCount > 0 && <span className="text-yellow-400">{errorCount} eşleşmedi </span>}
                </p>
              )}
            </div>
            <div className="flex gap-2">
              <Button
                onClick={handleClear}
                disabled={processing}
                className="bg-white/10 hover:bg-white/20 text-white font-semibold rounded-md"
                data-testid="bulk-clear-button"
              >
                Temizle
              </Button>
              <Button
                onClick={handleStart}
                disabled={processing || items.every(i => i.status !== STATUS.PENDING)}
                className="bg-[#F9182A] hover:bg-[#E50914] text-white font-semibold rounded-md"
                data-testid="bulk-start-button"
              >
                {processing ? (
                  <><Loader2 size={16} className="mr-2 animate-spin" />İşleniyor...</>
                ) : (
                  <><Upload size={16} className="mr-2" />Yüklemeyi Başlat</>
                )}
              </Button>
            </div>
          </div>

          <div className="space-y-2 max-h-96 overflow-y-auto" data-testid="bulk-items-list">
            {items.map((item) => (
              <div
                key={item.id}
                className="bg-[#0A0A0A] border border-white/5 rounded-md p-3 flex items-center gap-3"
                data-testid={`bulk-item-${item.filename}`}
              >
                <FileVideo size={20} className="text-gray-500 flex-shrink-0" />
                <div className="flex-1 min-w-0">
                  <p className="text-white text-sm truncate">{item.filename}</p>
                  <div className="flex items-center gap-3 text-xs text-gray-500 mt-1">
                    <span>{formatSize(item.size)}</span>
                    {item.match?.matched && (
                      <span className="text-blue-400">→ {item.match.title}</span>
                    )}
                  </div>
                  {item.status === STATUS.UPLOADING && (
                    <div className="mt-2 h-1 bg-white/5 rounded-full overflow-hidden">
                      <div
                        className="h-full bg-[#F9182A] transition-all"
                        style={{ width: `${item.progress}%` }}
                      />
                    </div>
                  )}
                  {item.error && (
                    <p className="text-xs text-red-400 mt-1">{item.error}</p>
                  )}
                </div>
                <div className="flex-shrink-0">
                  <StatusBadge item={item} />
                </div>
              </div>
            ))}
          </div>
        </>
      )}
    </div>
  );
}

export default BulkUploader;
