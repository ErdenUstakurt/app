# ErdenFlix - Product Requirements Document

## Original Problem Statement
Netflix benzeri, içinden gerçekten film ve dizi izlenebilen, ücretsiz, reklamsız web sitesi. Ad: ErdenFlix.

## User Choices
- **İçerik Kaynağı**: Kullanıcı filmleri "filminadı.mp4" olarak indirip yükleyecek
- **Film Veritabanı**: TMDb API (posterler, açıklamalar)
- **Özellikler**: Hepsi (arama, filtreleme, kategoriler, hesaplar, favoriler, izleme geçmişi)
- **Tasarım**: Netflix benzeri (dark theme, crimson accent)

## Architecture
- **Backend**: FastAPI + MongoDB + Emergent Object Storage (video dosyaları için)
- **Frontend**: React + Tailwind + Shadcn UI + Bebas Neue/Outfit fonts
- **Auth**: JWT tabanlı custom auth
- **Storage**: Emergent Object Storage (MP4 dosyaları için)

## Core Features (Implemented)
### Backend
- ✅ Kullanıcı kayıt/giriş (JWT)
- ✅ Film CRUD (admin only for create)
- ✅ Video yükleme (Object Storage)
- ✅ Video streaming
- ✅ Favoriler ekleme/çıkarma
- ✅ İzleme geçmişi kaydetme
- ✅ Film arama ve filtreleme
- ✅ TMDb API entegrasyonu (opsiyonel - key gerektirir)
- ✅ Admin rol yönetimi

### Frontend
- ✅ Login/Register sayfaları
- ✅ Netflix tarzı ana sayfa (hero + film grid)
- ✅ Film detay sayfası (video player ile)
- ✅ Video player (HTML5, tam ekran, ilerleme takibi)
- ✅ Arama ve kategori filtreleme
- ✅ Favoriler sayfası
- ✅ İzleme geçmişi sayfası
- ✅ Admin panel (film ekleme + video yükleme)
- ✅ Responsive navigation

## User Personas
1. **Normal Kullanıcı**: Film izler, favorilere ekler, geçmişini görür
2. **Admin**: Film ekler, video yükler, veritabanını yönetir

## Test Credentials
- Admin: admin@erdenflix.com / admin123
- Test User: test@test.com / test123

## Seed Data
12 örnek film TMDb posterleri ile eklendi:
Inception, Kara Şövalye, Yıldızlararası, Matrix, Ucuz Roman, Dövüş Kulübü, Forrest Gump, Gladyatör, Esaretin Bedeli, Avatar, Joker, Avengers Endgame

## Design Guidelines
- Background: #0A0A0A
- Primary: #F9182A (Laser Crimson)
- Heading font: Bebas Neue
- Body font: Outfit
- Movie card ratio: 2:3
- Hero section: 80vh height with gradient overlay

## Test Results (2026-07-24)
- Backend: 100% pass
- Frontend: 95% pass
- retest_needed: false

## Prioritized Backlog / Next Steps
- P1: Video oynatma testi (admin video yüklediğinde)
- P2: TMDb API key ile otomatik film içe aktarma
- P2: TV dizisi desteği (bölümler)
- P3: Kullanıcı profil resmi
- P3: Alt yazı desteği
