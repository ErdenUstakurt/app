from fastapi import FastAPI, APIRouter, HTTPException, Depends, Header, UploadFile, File, Query, status
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from fastapi.responses import StreamingResponse, Response
from dotenv import load_dotenv
from starlette.middleware.cors import CORSMiddleware
from motor.motor_asyncio import AsyncIOMotorClient
import os
import logging
from pathlib import Path
from pydantic import BaseModel, Field, ConfigDict, EmailStr
from typing import List, Optional
import uuid
from datetime import datetime, timezone, timedelta
import jwt
from passlib.context import CryptContext
import requests
import time
import json
import httpx
from io import BytesIO

ROOT_DIR = Path(__file__).parent
load_dotenv(ROOT_DIR / '.env')

# MongoDB connection
mongo_url = os.environ['MONGO_URL']
client = AsyncIOMotorClient(mongo_url)
db = client[os.environ['DB_NAME']]

# Auth setup
pwd_context = CryptContext(schemes=["bcrypt"], deprecated="auto")
security = HTTPBearer()
JWT_SECRET = os.environ.get('JWT_SECRET', 'your-secret-key')
JWT_ALGORITHM = "HS256"
JWT_EXPIRATION_HOURS = 24 * 7  # 1 week

# Object Storage setup
STORAGE_URL = "https://integrations.emergentagent.com/objstore/api/v1/storage"
EMERGENT_KEY = os.environ.get("EMERGENT_LLM_KEY")
APP_NAME = "erdenflix"
storage_key = None

# TMDb setup
TMDB_API_KEY = os.environ.get("TMDB_API_KEY", "")
TMDB_BASE_URL = "https://api.themoviedb.org/3"
IMAGE_BASE = "https://image.tmdb.org/t/p/"
tmdb_cache = {}
CACHE_TTL = 3600  # 1 hour

# Create the main app
app = FastAPI()
api_router = APIRouter(prefix="/api")

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

# ============ Object Storage Functions ============
def init_storage():
    global storage_key
    if storage_key:
        return storage_key
    try:
        resp = requests.post(f"{STORAGE_URL}/init", json={"emergent_key": EMERGENT_KEY}, timeout=30)
        resp.raise_for_status()
        storage_key = resp.json()["storage_key"]
        logger.info("Storage initialized successfully")
        return storage_key
    except Exception as e:
        logger.error(f"Storage init failed: {e}")
        raise

def put_object(path: str, data: bytes, content_type: str) -> dict:
    key = init_storage()
    resp = requests.put(
        f"{STORAGE_URL}/objects/{path}",
        headers={"X-Storage-Key": key, "Content-Type": content_type},
        data=data, timeout=300
    )
    resp.raise_for_status()
    return resp.json()

def get_object(path: str) -> tuple:
    key = init_storage()
    resp = requests.get(
        f"{STORAGE_URL}/objects/{path}",
        headers={"X-Storage-Key": key}, timeout=120
    )
    resp.raise_for_status()
    return resp.content, resp.headers.get("Content-Type", "application/octet-stream")

# ============ TMDb Functions ============
def tmdb_request(endpoint, params=None):
    if not TMDB_API_KEY:
        return None
    params = params or {}
    cache_key = f"{endpoint}_{json.dumps(params, sort_keys=True)}"
    cached = tmdb_cache.get(cache_key)
    if cached and time.time() - cached["ts"] < CACHE_TTL:
        return cached["data"]
    
    url = f"{TMDB_BASE_URL}{endpoint}"
    params["api_key"] = TMDB_API_KEY
    try:
        resp = requests.get(url, params=params, timeout=10)
        resp.raise_for_status()
        data = resp.json()
        tmdb_cache[cache_key] = {"data": data, "ts": time.time()}
        return data
    except Exception as e:
        logger.error(f"TMDb request failed: {e}")
        return None

def get_image_url(path, size="w500"):
    return f"{IMAGE_BASE}{size}{path}" if path else None

# ============ Pydantic Models ============
class UserRegister(BaseModel):
    name: str
    email: EmailStr
    password: str

class UserLogin(BaseModel):
    email: EmailStr
    password: str

class UserResponse(BaseModel):
    model_config = ConfigDict(extra="ignore")
    id: str
    name: str
    email: str
    role: str = "user"
    created_at: str

class MovieCreate(BaseModel):
    title: str
    overview: Optional[str] = None
    tmdb_id: Optional[int] = None
    genres: List[str] = []
    release_date: Optional[str] = None
    rating: Optional[float] = None
    duration: Optional[int] = None
    cast: List[str] = []
    poster_url: Optional[str] = None
    backdrop_url: Optional[str] = None

class MovieResponse(BaseModel):
    model_config = ConfigDict(extra="ignore")
    id: str
    title: str
    overview: Optional[str] = None
    tmdb_id: Optional[int] = None
    genres: List[str] = []
    release_date: Optional[str] = None
    rating: Optional[float] = None
    duration: Optional[int] = None
    cast: List[str] = []
    poster_url: Optional[str] = None
    backdrop_url: Optional[str] = None
    video_path: Optional[str] = None
    trailer_key: Optional[str] = None
    is_favorite: bool = False
    created_at: str

class WatchHistoryCreate(BaseModel):
    movie_id: str
    progress: float = 0.0

class SeriesCreate(BaseModel):
    title: str
    overview: Optional[str] = None
    tmdb_id: Optional[int] = None
    genres: List[str] = []
    first_air_date: Optional[str] = None
    rating: Optional[float] = None
    cast: List[str] = []
    poster_url: Optional[str] = None
    backdrop_url: Optional[str] = None
    number_of_seasons: Optional[int] = None

class SeriesResponse(BaseModel):
    model_config = ConfigDict(extra="ignore")
    id: str
    title: str
    overview: Optional[str] = None
    tmdb_id: Optional[int] = None
    genres: List[str] = []
    first_air_date: Optional[str] = None
    rating: Optional[float] = None
    cast: List[str] = []
    poster_url: Optional[str] = None
    backdrop_url: Optional[str] = None
    number_of_seasons: Optional[int] = None
    is_favorite: bool = False
    created_at: str

class EpisodeCreate(BaseModel):
    series_id: str
    season_number: int
    episode_number: int
    title: str
    overview: Optional[str] = None
    runtime: Optional[int] = None
    air_date: Optional[str] = None
    still_url: Optional[str] = None

class EpisodeResponse(BaseModel):
    model_config = ConfigDict(extra="ignore")
    id: str
    series_id: str
    season_number: int
    episode_number: int
    title: str
    overview: Optional[str] = None
    runtime: Optional[int] = None
    air_date: Optional[str] = None
    still_url: Optional[str] = None
    video_path: Optional[str] = None
    created_at: str

class WatchHistoryResponse(BaseModel):
    model_config = ConfigDict(extra="ignore")
    id: str
    user_id: str
    movie_id: str
    progress: float
    last_watched: str

# ============ Auth Functions ============
def hash_password(password: str) -> str:
    return pwd_context.hash(password)

def verify_password(plain_password: str, hashed_password: str) -> bool:
    return pwd_context.verify(plain_password, hashed_password)

def create_access_token(data: dict) -> str:
    to_encode = data.copy()
    expire = datetime.now(timezone.utc) + timedelta(hours=JWT_EXPIRATION_HOURS)
    to_encode.update({"exp": expire})
    return jwt.encode(to_encode, JWT_SECRET, algorithm=JWT_ALGORITHM)

async def get_current_user(credentials: HTTPAuthorizationCredentials = Depends(security)):
    try:
        token = credentials.credentials
        payload = jwt.decode(token, JWT_SECRET, algorithms=[JWT_ALGORITHM])
        user_id = payload.get("sub")
        if not user_id:
            raise HTTPException(status_code=401, detail="Invalid token")
        user = await db.users.find_one({"id": user_id}, {"_id": 0})
        if not user:
            raise HTTPException(status_code=401, detail="User not found")
        return user
    except jwt.ExpiredSignatureError:
        raise HTTPException(status_code=401, detail="Token expired")
    except jwt.InvalidTokenError:
        raise HTTPException(status_code=401, detail="Invalid token")

# ============ Routes ============
@api_router.get("/")
async def root():
    return {"message": "ErdenFlix API is running"}

# ============ Auth Routes ============
@api_router.post("/auth/register")
async def register(user_data: UserRegister):
    existing_user = await db.users.find_one({"email": user_data.email}, {"_id": 0})
    if existing_user:
        raise HTTPException(status_code=400, detail="Email already registered")
    
    user_id = str(uuid.uuid4())
    user_doc = {
        "id": user_id,
        "name": user_data.name,
        "email": user_data.email,
        "password_hash": hash_password(user_data.password),
        "role": "user",
        "favorites": [],
        "created_at": datetime.now(timezone.utc).isoformat()
    }
    
    await db.users.insert_one(user_doc)
    
    token = create_access_token({"sub": user_id})
    return {
        "token": token,
        "user": UserResponse(
            id=user_id,
            name=user_data.name,
            email=user_data.email,
            role="user",
            created_at=user_doc["created_at"]
        )
    }

@api_router.post("/auth/login")
async def login(credentials: UserLogin):
    user = await db.users.find_one({"email": credentials.email}, {"_id": 0})
    if not user or not verify_password(credentials.password, user["password_hash"]):
        raise HTTPException(status_code=401, detail="Invalid email or password")
    
    token = create_access_token({"sub": user["id"]})
    return {
        "token": token,
        "user": UserResponse(
            id=user["id"],
            name=user["name"],
            email=user["email"],
            role=user.get("role", "user"),
            created_at=user["created_at"]
        )
    }

@api_router.get("/auth/me", response_model=UserResponse)
async def get_me(current_user: dict = Depends(get_current_user)):
    return UserResponse(**current_user)

# ============ Movie Routes ============
@api_router.get("/movies", response_model=List[MovieResponse])
async def get_movies(
    genre: Optional[str] = None,
    search: Optional[str] = None,
    current_user: dict = Depends(get_current_user)
):
    query = {}
    if genre:
        query["genres"] = genre
    if search:
        query["title"] = {"$regex": search, "$options": "i"}
    
    movies = await db.movies.find(query, {"_id": 0}).to_list(1000)
    
    # Add is_favorite flag
    user_favorites = current_user.get("favorites", [])
    for movie in movies:
        movie["is_favorite"] = movie["id"] in user_favorites
    
    return movies

@api_router.get("/movies/{movie_id}", response_model=MovieResponse)
async def get_movie(movie_id: str, current_user: dict = Depends(get_current_user)):
    movie = await db.movies.find_one({"id": movie_id}, {"_id": 0})
    if not movie:
        raise HTTPException(status_code=404, detail="Movie not found")
    
    movie["is_favorite"] = movie["id"] in current_user.get("favorites", [])
    return MovieResponse(**movie)

@api_router.post("/movies", response_model=MovieResponse)
async def create_movie(movie_data: MovieCreate, current_user: dict = Depends(get_current_user)):
    if current_user.get("role") != "admin":
        raise HTTPException(status_code=403, detail="Admin access required")
    
    movie_id = str(uuid.uuid4())
    movie_doc = {
        "id": movie_id,
        **movie_data.model_dump(),
        "video_path": None,
        "created_at": datetime.now(timezone.utc).isoformat()
    }
    
    await db.movies.insert_one(movie_doc)
    movie_doc["is_favorite"] = False
    return MovieResponse(**movie_doc)

@api_router.post("/movies/{movie_id}/upload-video")
async def upload_movie_video(
    movie_id: str,
    file: UploadFile = File(...),
    current_user: dict = Depends(get_current_user)
):
    if current_user.get("role") != "admin":
        raise HTTPException(status_code=403, detail="Admin access required")
    
    movie = await db.movies.find_one({"id": movie_id}, {"_id": 0})
    if not movie:
        raise HTTPException(status_code=404, detail="Movie not found")
    
    # Upload to object storage
    ext = file.filename.split(".")[-1] if "." in file.filename else "mp4"
    storage_path = f"{APP_NAME}/videos/{movie_id}.{ext}"
    data = await file.read()
    
    result = put_object(storage_path, data, file.content_type or "video/mp4")
    
    # Update movie with video path
    await db.movies.update_one(
        {"id": movie_id},
        {"$set": {"video_path": result["path"]}}
    )
    
    return {"message": "Video uploaded successfully", "path": result["path"]}

@api_router.get("/admin/movies/match")
async def match_movie_by_filename(
    filename: str = Query(..., description="Filename e.g. 'The Matrix.mp4'"),
    current_user: dict = Depends(get_current_user)
):
    """Try to match a filename to a movie in the DB by title."""
    if current_user.get("role") != "admin":
        raise HTTPException(status_code=403, detail="Admin access required")
    
    import re
    # Remove extension
    name = re.sub(r'\.(mp4|mkv|avi|mov|webm|m4v)$', '', filename, flags=re.IGNORECASE)
    # Remove brackets/parens content: [1080p], (2020), etc.
    name = re.sub(r'\[.*?\]|\(.*?\)', '', name)
    # Remove year and everything after (e.g., ".1999.BluRay" or " 1999 1080p")
    name = re.sub(r'[\s\._\-]+(19|20)\d{2}.*$', '', name)
    # Remove common quality/source suffixes
    name = re.sub(r'[\s\._\-]+(1080p|720p|480p|2160p|4k|bluray|webrip|hdrip|dvdrip|x264|x265|h264|hevc).*$', '', name, flags=re.IGNORECASE)
    # Normalize separators
    name = re.sub(r'[._\-]+', ' ', name).strip()
    name = re.sub(r'\s+', ' ', name)
    
    if len(name) < 2:
        return {"matched": False, "query": name}
    
    # Try exact match first (case-insensitive)
    exact = await db.movies.find_one(
        {"title": {"$regex": f"^{re.escape(name)}$", "$options": "i"}},
        {"_id": 0}
    )
    if exact:
        return {
            "matched": True,
            "movie_id": exact["id"],
            "title": exact["title"],
            "poster_url": exact.get("poster_url"),
            "already_uploaded": bool(exact.get("video_path")),
            "match_type": "exact",
            "query": name
        }
    
    # Strip leading articles: "The X" -> "X", "A X" -> "X", "An X" -> "X"
    stripped = re.sub(r'^(the|a|an)\s+', '', name, flags=re.IGNORECASE).strip()
    if stripped and stripped.lower() != name.lower():
        exact_stripped = await db.movies.find_one(
            {"title": {"$regex": f"^{re.escape(stripped)}$", "$options": "i"}},
            {"_id": 0}
        )
        if exact_stripped:
            return {
                "matched": True,
                "movie_id": exact_stripped["id"],
                "title": exact_stripped["title"],
                "poster_url": exact_stripped.get("poster_url"),
                "already_uploaded": bool(exact_stripped.get("video_path")),
                "match_type": "exact_stripped",
                "query": name
            }
    
    # Try partial (case-insensitive contains) with either form
    search_term = stripped or name
    candidates = await db.movies.find(
        {"title": {"$regex": re.escape(search_term), "$options": "i"}},
        {"_id": 0}
    ).limit(3).to_list(3)
    
    if candidates:
        best = candidates[0]
        return {
            "matched": True,
            "movie_id": best["id"],
            "title": best["title"],
            "poster_url": best.get("poster_url"),
            "already_uploaded": bool(best.get("video_path")),
            "match_type": "partial",
            "query": name,
            "alternates": [{"id": c["id"], "title": c["title"]} for c in candidates[1:]]
        }
    
    return {"matched": False, "query": name}

@api_router.get("/admin/episodes/match")
async def match_episode_by_filename(
    filename: str = Query(..., description="Filename e.g. 'Breaking Bad S01E01.mp4'"),
    current_user: dict = Depends(get_current_user)
):
    """Try to match a filename to a TV episode: series name + season + episode number."""
    if current_user.get("role") != "admin":
        raise HTTPException(status_code=403, detail="Admin access required")
    
    import re
    # Remove extension
    name = re.sub(r'\.(mp4|mkv|avi|mov|webm|m4v)$', '', filename, flags=re.IGNORECASE)
    
    # Try to extract season+episode
    # Patterns: S01E01, s1e01, 1x01, Season 1 Episode 1
    season, episode = None, None
    m = re.search(r'[Ss](\d{1,2})[\s\-\._]*[Ee](\d{1,3})', name)
    if m:
        season, episode = int(m.group(1)), int(m.group(2))
        # Remove S01E01 part from name for series title
        series_query = name[:m.start()].strip()
    else:
        m = re.search(r'(\d{1,2})[xX](\d{1,3})', name)
        if m:
            season, episode = int(m.group(1)), int(m.group(2))
            series_query = name[:m.start()].strip()
        else:
            m = re.search(r'[Ss]eason\s*(\d{1,2}).*?[Ee]pisode\s*(\d{1,3})', name, flags=re.IGNORECASE)
            if m:
                season, episode = int(m.group(1)), int(m.group(2))
                series_query = name[:m.start()].strip()
            else:
                series_query = name
    
    if season is None or episode is None:
        return {"matched": False, "reason": "Sezon/bölüm bilgisi bulunamadı", "filename": filename}
    
    # Clean series title
    series_query = re.sub(r'\[.*?\]|\(.*?\)', '', series_query)
    series_query = re.sub(r'[\s\._\-]+(19|20)\d{2}.*$', '', series_query)
    series_query = re.sub(r'[\s\._\-]+(1080p|720p|480p|2160p|4k|bluray|webrip|hdrip|x264|x265|h264|hevc).*$', '', series_query, flags=re.IGNORECASE)
    series_query = re.sub(r'[._\-]+', ' ', series_query).strip()
    series_query = re.sub(r'\s+', ' ', series_query)
    
    if len(series_query) < 2:
        return {"matched": False, "reason": "Dizi adı çok kısa", "filename": filename}
    
    # Find series (exact, then article strip, then partial)
    series = await db.series.find_one(
        {"title": {"$regex": f"^{re.escape(series_query)}$", "$options": "i"}},
        {"_id": 0}
    )
    
    if not series:
        stripped = re.sub(r'^(the|a|an)\s+', '', series_query, flags=re.IGNORECASE).strip()
        if stripped and stripped.lower() != series_query.lower():
            series = await db.series.find_one(
                {"title": {"$regex": f"^{re.escape(stripped)}$", "$options": "i"}},
                {"_id": 0}
            )
    
    if not series:
        candidates = await db.series.find(
            {"title": {"$regex": re.escape(series_query), "$options": "i"}},
            {"_id": 0}
        ).limit(1).to_list(1)
        if candidates:
            series = candidates[0]
    
    if not series:
        return {"matched": False, "reason": f"Dizi bulunamadı: '{series_query}'", "filename": filename, "season": season, "episode": episode}
    
    # Find the specific episode
    ep = await db.episodes.find_one({
        "series_id": series["id"],
        "season_number": season,
        "episode_number": episode
    }, {"_id": 0})
    
    if not ep:
        return {
            "matched": False,
            "reason": f"'{series['title']}' S{season}E{episode} bölümü bulunamadı",
            "series_title": series["title"],
            "season": season,
            "episode": episode
        }
    
    return {
        "matched": True,
        "episode_id": ep["id"],
        "series_title": series["title"],
        "series_id": series["id"],
        "season_number": season,
        "episode_number": episode,
        "episode_title": ep.get("title"),
        "already_uploaded": bool(ep.get("video_path")),
        "series_query": series_query
    }

@api_router.get("/movies/{movie_id}/stream")
async def stream_movie(
    movie_id: str,
    current_user: dict = Depends(get_current_user)
):
    movie = await db.movies.find_one({"id": movie_id}, {"_id": 0})
    if not movie or not movie.get("video_path"):
        raise HTTPException(status_code=404, detail="Movie video not found")
    
    try:
        data, content_type = get_object(movie["video_path"])
        return Response(content=data, media_type=content_type)
    except Exception as e:
        logger.error(f"Error streaming movie: {e}")
        raise HTTPException(status_code=500, detail="Error streaming movie")

@api_router.get("/movies/{movie_id}/trailer")
async def get_movie_trailer(
    movie_id: str,
    current_user: dict = Depends(get_current_user)
):
    """Get YouTube trailer key for a movie from TMDb."""
    movie = await db.movies.find_one({"id": movie_id}, {"_id": 0})
    if not movie:
        raise HTTPException(status_code=404, detail="Movie not found")
    
    # Check cache
    if movie.get("trailer_key"):
        return {"trailer_key": movie["trailer_key"], "source": "cache"}
    
    tmdb_id = movie.get("tmdb_id")
    if not tmdb_id or not TMDB_API_KEY:
        return {"trailer_key": None}
    
    # Try Turkish first, then English
    for lang in ["tr-TR", "en-US"]:
        data = tmdb_request(f"/movie/{tmdb_id}/videos", {"language": lang})
        if not data:
            continue
        
        results = data.get("results", [])
        # Priority: official trailer > any trailer > teaser
        trailer_key = None
        for v in results:
            if v.get("type") == "Trailer" and v.get("site") == "YouTube" and v.get("official"):
                trailer_key = v.get("key")
                break
        if not trailer_key:
            for v in results:
                if v.get("type") == "Trailer" and v.get("site") == "YouTube":
                    trailer_key = v.get("key")
                    break
        if not trailer_key:
            for v in results:
                if v.get("type") == "Teaser" and v.get("site") == "YouTube":
                    trailer_key = v.get("key")
                    break
        
        if trailer_key:
            # Cache in DB
            await db.movies.update_one(
                {"id": movie_id},
                {"$set": {"trailer_key": trailer_key}}
            )
            return {"trailer_key": trailer_key, "source": "tmdb"}
    
    return {"trailer_key": None}

@api_router.get("/series/{series_id}/trailer")
async def get_series_trailer(
    series_id: str,
    current_user: dict = Depends(get_current_user)
):
    """Get YouTube trailer key for a series from TMDb."""
    series = await db.series.find_one({"id": series_id}, {"_id": 0})
    if not series:
        raise HTTPException(status_code=404, detail="Series not found")
    
    if series.get("trailer_key"):
        return {"trailer_key": series["trailer_key"], "source": "cache"}
    
    tmdb_id = series.get("tmdb_id")
    if not tmdb_id or not TMDB_API_KEY:
        return {"trailer_key": None}
    
    for lang in ["tr-TR", "en-US"]:
        data = tmdb_request(f"/tv/{tmdb_id}/videos", {"language": lang})
        if not data:
            continue
        
        results = data.get("results", [])
        trailer_key = None
        for v in results:
            if v.get("type") == "Trailer" and v.get("site") == "YouTube" and v.get("official"):
                trailer_key = v.get("key")
                break
        if not trailer_key:
            for v in results:
                if v.get("type") == "Trailer" and v.get("site") == "YouTube":
                    trailer_key = v.get("key")
                    break
        if not trailer_key:
            for v in results:
                if v.get("type") == "Teaser" and v.get("site") == "YouTube":
                    trailer_key = v.get("key")
                    break
        
        if trailer_key:
            await db.series.update_one(
                {"id": series_id},
                {"$set": {"trailer_key": trailer_key}}
            )
            return {"trailer_key": trailer_key, "source": "tmdb"}
    
    return {"trailer_key": None}

# ============ Favorites Routes ============
@api_router.post("/movies/{movie_id}/favorite")
async def add_to_favorites(movie_id: str, current_user: dict = Depends(get_current_user)):
    movie = await db.movies.find_one({"id": movie_id}, {"_id": 0})
    if not movie:
        raise HTTPException(status_code=404, detail="Movie not found")
    
    await db.users.update_one(
        {"id": current_user["id"]},
        {"$addToSet": {"favorites": movie_id}}
    )
    
    return {"message": "Added to favorites"}

@api_router.delete("/movies/{movie_id}/favorite")
async def remove_from_favorites(movie_id: str, current_user: dict = Depends(get_current_user)):
    await db.users.update_one(
        {"id": current_user["id"]},
        {"$pull": {"favorites": movie_id}}
    )
    
    return {"message": "Removed from favorites"}

@api_router.get("/favorites", response_model=List[MovieResponse])
async def get_favorites(current_user: dict = Depends(get_current_user)):
    favorite_ids = current_user.get("favorites", [])
    if not favorite_ids:
        return []
    
    movies = await db.movies.find({"id": {"$in": favorite_ids}}, {"_id": 0}).to_list(1000)
    for movie in movies:
        movie["is_favorite"] = True
    
    return movies

# ============ Watch History Routes ============
@api_router.post("/watch-history")
async def save_watch_progress(
    history_data: WatchHistoryCreate,
    current_user: dict = Depends(get_current_user)
):
    existing = await db.watch_history.find_one({
        "user_id": current_user["id"],
        "movie_id": history_data.movie_id
    }, {"_id": 0})
    
    if existing:
        await db.watch_history.update_one(
            {"id": existing["id"]},
            {
                "$set": {
                    "progress": history_data.progress,
                    "last_watched": datetime.now(timezone.utc).isoformat()
                }
            }
        )
        return {"message": "Progress updated"}
    else:
        history_id = str(uuid.uuid4())
        history_doc = {
            "id": history_id,
            "user_id": current_user["id"],
            "movie_id": history_data.movie_id,
            "progress": history_data.progress,
            "last_watched": datetime.now(timezone.utc).isoformat()
        }
        await db.watch_history.insert_one(history_doc)
        return {"message": "Progress saved"}

@api_router.get("/watch-history")
async def get_watch_history(current_user: dict = Depends(get_current_user)):
    history = await db.watch_history.find(
        {"user_id": current_user["id"]},
        {"_id": 0}
    ).sort("last_watched", -1).to_list(100)
    
    if not history:
        return []
    
    movie_ids = [h["movie_id"] for h in history]
    movies = await db.movies.find({"id": {"$in": movie_ids}}, {"_id": 0}).to_list(1000)
    movies_map = {m["id"]: m for m in movies}
    
    user_favorites = current_user.get("favorites", [])
    
    # Build ordered list with progress
    result = []
    for h in history:
        movie = movies_map.get(h["movie_id"])
        if not movie:
            continue
        movie["is_favorite"] = movie["id"] in user_favorites
        result.append({
            "movie": movie,
            "progress": h.get("progress", 0.0),
            "last_watched": h.get("last_watched")
        })
    
    return result

@api_router.get("/home/rows")
async def get_home_rows(current_user: dict = Depends(get_current_user)):
    """Return categorized rows for the home page in a single call."""
    user_favorites = current_user.get("favorites", [])
    series_favorites = current_user.get("series_favorites", [])
    
    def _mark_movie_fav(items):
        for m in items:
            m["is_favorite"] = m["id"] in user_favorites
        return items
    
    def _mark_series_fav(items):
        for s in items:
            s["is_favorite"] = s["id"] in series_favorites
        return items
    
    # Trending: use TMDb-imported movies sorted by rating (as proxy for trend)
    trending = await db.movies.find(
        {"tmdb_id": {"$ne": None}, "poster_url": {"$ne": None}},
        {"_id": 0}
    ).sort("rating", -1).limit(20).to_list(20)
    
    # Popular: highest rated with vote count implied by tmdb
    popular = await db.movies.find(
        {"poster_url": {"$ne": None}},
        {"_id": 0}
    ).sort([("created_at", -1)]).limit(20).to_list(20)
    
    # By genres
    genre_rows = {}
    for genre in ["Aksiyon", "Dram", "Komedi", "Bilim Kurgu", "Korku"]:
        genre_rows[genre] = await db.movies.find(
            {"genres": genre, "poster_url": {"$ne": None}},
            {"_id": 0}
        ).limit(20).to_list(20)
    
    # Popular series
    popular_series = await db.series.find(
        {"poster_url": {"$ne": None}},
        {"_id": 0}
    ).sort("rating", -1).limit(20).to_list(20)
    
    # Continue watching - watch history with progress < 95%
    history = await db.watch_history.find(
        {"user_id": current_user["id"], "progress": {"$lt": 95}},
        {"_id": 0}
    ).sort("last_watched", -1).limit(15).to_list(15)
    
    continue_watching = []
    if history:
        movie_ids = [h["movie_id"] for h in history]
        movies = await db.movies.find({"id": {"$in": movie_ids}}, {"_id": 0}).to_list(100)
        movies_map = {m["id"]: m for m in movies}
        for h in history:
            movie = movies_map.get(h["movie_id"])
            if movie:
                movie["is_favorite"] = movie["id"] in user_favorites
                continue_watching.append({
                    "movie": movie,
                    "progress": h.get("progress", 0.0)
                })
    
    return {
        "continue_watching": continue_watching,
        "trending": _mark_movie_fav(trending),
        "popular": _mark_movie_fav(popular),
        "popular_series": _mark_series_fav(popular_series),
        "genre_rows": {k: _mark_movie_fav(v) for k, v in genre_rows.items()}
    }

@api_router.get("/episodes/{episode_id}/next")
async def get_next_episode(episode_id: str, current_user: dict = Depends(get_current_user)):
    """Get the next episode in the same series."""
    episode = await db.episodes.find_one({"id": episode_id}, {"_id": 0})
    if not episode:
        raise HTTPException(status_code=404, detail="Episode not found")
    
    # Find next in same season
    next_ep = await db.episodes.find_one({
        "series_id": episode["series_id"],
        "season_number": episode["season_number"],
        "episode_number": episode["episode_number"] + 1
    }, {"_id": 0})
    
    # If none, try first of next season
    if not next_ep:
        next_ep = await db.episodes.find_one({
            "series_id": episode["series_id"],
            "season_number": episode["season_number"] + 1,
            "episode_number": 1
        }, {"_id": 0})
    
    if not next_ep:
        return {"next_episode": None}
    
    return {"next_episode": next_ep}


# ============ TMDb Routes ============
@api_router.get("/tmdb/trending")
async def get_trending_movies(current_user: dict = Depends(get_current_user)):
    data = tmdb_request("/trending/movie/week")
    if not data:
        return {"results": []}
    
    results = data.get("results", [])
    for item in results:
        item["poster_url"] = get_image_url(item.get("poster_path"), "w500")
        item["backdrop_url"] = get_image_url(item.get("backdrop_path"), "w1280")
    
    return {"results": results}

@api_router.get("/tmdb/search")
async def search_tmdb(q: str, current_user: dict = Depends(get_current_user)):
    data = tmdb_request("/search/movie", {"query": q})
    if not data:
        return {"results": []}
    
    results = data.get("results", [])
    for item in results:
        item["poster_url"] = get_image_url(item.get("poster_path"), "w500")
        item["backdrop_url"] = get_image_url(item.get("backdrop_path"), "w1280")
    
    return {"results": results}

@api_router.get("/tmdb/genres")
async def get_tmdb_genres(current_user: dict = Depends(get_current_user)):
    data = tmdb_request("/genre/movie/list")
    if not data:
        return {"genres": []}
    return {"genres": data.get("genres", [])}

# ============ Admin: Create admin user ============
@api_router.post("/admin/create-first-admin")
async def create_admin():
    existing_admin = await db.users.find_one({"role": "admin"}, {"_id": 0})
    if existing_admin:
        raise HTTPException(status_code=400, detail="Admin already exists")
    
    admin_id = str(uuid.uuid4())
    admin_doc = {
        "id": admin_id,
        "name": "Admin",
        "email": "admin@erdenflix.com",
        "password_hash": hash_password("admin123"),
        "role": "admin",
        "favorites": [],
        "created_at": datetime.now(timezone.utc).isoformat()
    }
    
    await db.users.insert_one(admin_doc)
    return {"message": "Admin created", "email": "admin@erdenflix.com", "password": "admin123"}

# ============ TMDb Import (Admin only) ============
# Turkish genre mapping (Movies)
GENRE_TR_MAP = {
    28: "Aksiyon", 12: "Macera", 16: "Animasyon", 35: "Komedi",
    80: "Suç", 99: "Belgesel", 18: "Dram", 10751: "Aile",
    14: "Fantezi", 36: "Tarih", 27: "Korku", 10402: "Müzik",
    9648: "Gizem", 10749: "Romantik", 878: "Bilim Kurgu",
    10770: "TV Filmi", 53: "Gerilim", 10752: "Savaş", 37: "Western"
}

# Turkish genre mapping (TV Shows)
TV_GENRE_TR_MAP = {
    10759: "Aksiyon & Macera", 16: "Animasyon", 35: "Komedi", 80: "Suç",
    99: "Belgesel", 18: "Dram", 10751: "Aile", 10762: "Çocuk",
    9648: "Gizem", 10763: "Haber", 10764: "Reality", 10765: "Bilim Kurgu & Fantastik",
    10766: "Pembe Dizi", 10767: "Talk Show", 10768: "Savaş & Politika", 37: "Western"
}

def _translate_genres(genre_ids_or_objects, is_tv=False):
    """Handle both genre_ids (list of ints) and genres (list of {id, name})"""
    if not genre_ids_or_objects:
        return []
    genre_map = TV_GENRE_TR_MAP if is_tv else GENRE_TR_MAP
    result = []
    for g in genre_ids_or_objects:
        if isinstance(g, dict):
            gid = g.get("id")
        else:
            gid = g
        tr_name = genre_map.get(gid)
        if tr_name:
            result.append(tr_name)
    return result

async def _import_tmdb_movies(results):
    """Import list of TMDb movie results into DB. Skip duplicates by tmdb_id."""
    imported = 0
    skipped = 0
    for item in results:
        tmdb_id = item.get("id")
        if not tmdb_id:
            continue
        
        # Skip if already exists
        existing = await db.movies.find_one({"tmdb_id": tmdb_id}, {"_id": 0})
        if existing:
            skipped += 1
            continue
        
        genres = _translate_genres(item.get("genre_ids") or item.get("genres", []))
        
        movie_doc = {
            "id": str(uuid.uuid4()),
            "title": item.get("title") or item.get("name") or "Unknown",
            "tmdb_id": tmdb_id,
            "overview": item.get("overview") or "",
            "genres": genres,
            "release_date": item.get("release_date") or item.get("first_air_date"),
            "rating": item.get("vote_average"),
            "duration": item.get("runtime"),
            "cast": [],
            "poster_url": get_image_url(item.get("poster_path"), "w500"),
            "backdrop_url": get_image_url(item.get("backdrop_path"), "w1280"),
            "video_path": None,
            "created_at": datetime.now(timezone.utc).isoformat()
        }
        
        await db.movies.insert_one(movie_doc)
        imported += 1
    
    return imported, skipped

@api_router.post("/admin/tmdb/import")
async def tmdb_import(
    category: str = Query("popular", description="popular, top_rated, now_playing, upcoming, trending"),
    pages: int = Query(1, ge=1, le=50, description="Number of pages to import (20 movies per page)"),
    current_user: dict = Depends(get_current_user)
):
    if current_user.get("role") != "admin":
        raise HTTPException(status_code=403, detail="Admin access required")
    
    if not TMDB_API_KEY:
        raise HTTPException(
            status_code=400,
            detail="TMDb API key gerekli. Lütfen backend/.env dosyasına TMDB_API_KEY ekleyin. Ücretsiz key almak için: https://www.themoviedb.org/settings/api"
        )
    
    valid_categories = ["popular", "top_rated", "now_playing", "upcoming", "trending"]
    if category not in valid_categories:
        raise HTTPException(status_code=400, detail=f"Kategori şunlardan biri olmalı: {valid_categories}")
    
    total_imported = 0
    total_skipped = 0
    
    for page in range(1, pages + 1):
        if category == "trending":
            data = tmdb_request("/trending/movie/week", {"page": page, "language": "tr-TR"})
        else:
            data = tmdb_request(f"/movie/{category}", {"page": page, "language": "tr-TR"})
        
        if not data:
            break
        
        results = data.get("results", [])
        if not results:
            break
        
        imported, skipped = await _import_tmdb_movies(results)
        total_imported += imported
        total_skipped += skipped
    
    return {
        "message": f"İçe aktarma tamamlandı",
        "imported": total_imported,
        "skipped_duplicates": total_skipped,
        "category": category,
        "pages": pages
    }

@api_router.post("/admin/tmdb/import-by-genre")
async def tmdb_import_by_genre(
    genre_id: int = Query(..., description="TMDb genre ID"),
    pages: int = Query(1, ge=1, le=50),
    current_user: dict = Depends(get_current_user)
):
    if current_user.get("role") != "admin":
        raise HTTPException(status_code=403, detail="Admin access required")
    
    if not TMDB_API_KEY:
        raise HTTPException(status_code=400, detail="TMDb API key gerekli")
    
    total_imported = 0
    total_skipped = 0
    
    for page in range(1, pages + 1):
        data = tmdb_request("/discover/movie", {
            "with_genres": genre_id,
            "sort_by": "popularity.desc",
            "page": page,
            "language": "tr-TR"
        })
        
        if not data:
            break
        
        results = data.get("results", [])
        if not results:
            break
        
        imported, skipped = await _import_tmdb_movies(results)
        total_imported += imported
        total_skipped += skipped
    
    return {
        "message": "İçe aktarma tamamlandı",
        "imported": total_imported,
        "skipped_duplicates": total_skipped,
        "genre_id": genre_id
    }

@api_router.get("/admin/tmdb/status")
async def tmdb_status(current_user: dict = Depends(get_current_user)):
    if current_user.get("role") != "admin":
        raise HTTPException(status_code=403, detail="Admin access required")
    
    total_movies = await db.movies.count_documents({})
    tmdb_movies = await db.movies.count_documents({"tmdb_id": {"$ne": None}})
    total_series = await db.series.count_documents({})
    tmdb_series = await db.series.count_documents({"tmdb_id": {"$ne": None}})
    total_episodes = await db.episodes.count_documents({})
    trailers_cached = await db.movies.count_documents({"trailer_key": {"$ne": None}})
    
    return {
        "tmdb_configured": bool(TMDB_API_KEY),
        "total_movies": total_movies,
        "tmdb_imported": tmdb_movies,
        "total_series": total_series,
        "tmdb_series": tmdb_series,
        "total_episodes": total_episodes,
        "trailers_cached": trailers_cached
    }

@api_router.post("/admin/tmdb/prefetch-trailers")
async def prefetch_all_trailers(
    limit: int = Query(500, ge=1, le=2000),
    current_user: dict = Depends(get_current_user)
):
    """Prefetch YouTube trailer keys for all TMDb-backed movies and series without a cached trailer."""
    if current_user.get("role") != "admin":
        raise HTTPException(status_code=403, detail="Admin access required")
    
    if not TMDB_API_KEY:
        raise HTTPException(status_code=400, detail="TMDb API key gerekli")
    
    # Movies without cached trailer
    movies = await db.movies.find(
        {"tmdb_id": {"$ne": None}, "trailer_key": {"$in": [None, ""]}},
        {"_id": 0, "id": 1, "tmdb_id": 1}
    ).limit(limit).to_list(limit)
    
    movie_found = 0
    for m in movies:
        tmdb_id = m["tmdb_id"]
        trailer_key = None
        for lang in ["tr-TR", "en-US"]:
            data = tmdb_request(f"/movie/{tmdb_id}/videos", {"language": lang})
            if not data:
                continue
            for v in data.get("results", []):
                if v.get("type") == "Trailer" and v.get("site") == "YouTube" and v.get("official"):
                    trailer_key = v.get("key"); break
            if not trailer_key:
                for v in data.get("results", []):
                    if v.get("type") == "Trailer" and v.get("site") == "YouTube":
                        trailer_key = v.get("key"); break
            if not trailer_key:
                for v in data.get("results", []):
                    if v.get("type") == "Teaser" and v.get("site") == "YouTube":
                        trailer_key = v.get("key"); break
            if trailer_key:
                break
        
        if trailer_key:
            await db.movies.update_one(
                {"id": m["id"]},
                {"$set": {"trailer_key": trailer_key}}
            )
            movie_found += 1
    
    # Series without cached trailer
    series_list = await db.series.find(
        {"tmdb_id": {"$ne": None}, "trailer_key": {"$in": [None, ""]}},
        {"_id": 0, "id": 1, "tmdb_id": 1}
    ).limit(limit).to_list(limit)
    
    series_found = 0
    for s in series_list:
        tmdb_id = s["tmdb_id"]
        trailer_key = None
        for lang in ["tr-TR", "en-US"]:
            data = tmdb_request(f"/tv/{tmdb_id}/videos", {"language": lang})
            if not data:
                continue
            for v in data.get("results", []):
                if v.get("type") == "Trailer" and v.get("site") == "YouTube" and v.get("official"):
                    trailer_key = v.get("key"); break
            if not trailer_key:
                for v in data.get("results", []):
                    if v.get("type") == "Trailer" and v.get("site") == "YouTube":
                        trailer_key = v.get("key"); break
            if not trailer_key:
                for v in data.get("results", []):
                    if v.get("type") == "Teaser" and v.get("site") == "YouTube":
                        trailer_key = v.get("key"); break
            if trailer_key:
                break
        
        if trailer_key:
            await db.series.update_one(
                {"id": s["id"]},
                {"$set": {"trailer_key": trailer_key}}
            )
            series_found += 1
    
    return {
        "message": "Fragmanlar önden yüklendi",
        "movies_processed": len(movies),
        "movies_trailer_found": movie_found,
        "series_processed": len(series_list),
        "series_trailer_found": series_found
    }

# ============ Series (TV Show) Routes ============
@api_router.get("/series", response_model=List[SeriesResponse])
async def get_series_list(
    genre: Optional[str] = None,
    search: Optional[str] = None,
    current_user: dict = Depends(get_current_user)
):
    query = {}
    if genre:
        query["genres"] = genre
    if search:
        query["title"] = {"$regex": search, "$options": "i"}
    
    series_list = await db.series.find(query, {"_id": 0}).to_list(2000)
    
    user_favorites = current_user.get("series_favorites", [])
    for s in series_list:
        s["is_favorite"] = s["id"] in user_favorites
    
    return series_list

@api_router.get("/series/{series_id}", response_model=SeriesResponse)
async def get_series(series_id: str, current_user: dict = Depends(get_current_user)):
    series = await db.series.find_one({"id": series_id}, {"_id": 0})
    if not series:
        raise HTTPException(status_code=404, detail="Series not found")
    
    series["is_favorite"] = series["id"] in current_user.get("series_favorites", [])
    return SeriesResponse(**series)

@api_router.get("/series/{series_id}/episodes", response_model=List[EpisodeResponse])
async def get_series_episodes(series_id: str, current_user: dict = Depends(get_current_user)):
    series = await db.series.find_one({"id": series_id}, {"_id": 0})
    if not series:
        raise HTTPException(status_code=404, detail="Series not found")
    
    episodes = await db.episodes.find(
        {"series_id": series_id},
        {"_id": 0}
    ).sort([("season_number", 1), ("episode_number", 1)]).to_list(5000)
    
    return episodes

@api_router.post("/series", response_model=SeriesResponse)
async def create_series(series_data: SeriesCreate, current_user: dict = Depends(get_current_user)):
    if current_user.get("role") != "admin":
        raise HTTPException(status_code=403, detail="Admin access required")
    
    series_id = str(uuid.uuid4())
    series_doc = {
        "id": series_id,
        **series_data.model_dump(),
        "created_at": datetime.now(timezone.utc).isoformat()
    }
    
    await db.series.insert_one(series_doc)
    series_doc["is_favorite"] = False
    return SeriesResponse(**series_doc)

@api_router.post("/episodes", response_model=EpisodeResponse)
async def create_episode(episode_data: EpisodeCreate, current_user: dict = Depends(get_current_user)):
    if current_user.get("role") != "admin":
        raise HTTPException(status_code=403, detail="Admin access required")
    
    series = await db.series.find_one({"id": episode_data.series_id}, {"_id": 0})
    if not series:
        raise HTTPException(status_code=404, detail="Series not found")
    
    episode_id = str(uuid.uuid4())
    episode_doc = {
        "id": episode_id,
        **episode_data.model_dump(),
        "video_path": None,
        "created_at": datetime.now(timezone.utc).isoformat()
    }
    
    await db.episodes.insert_one(episode_doc)
    return EpisodeResponse(**episode_doc)

@api_router.post("/episodes/{episode_id}/upload-video")
async def upload_episode_video(
    episode_id: str,
    file: UploadFile = File(...),
    current_user: dict = Depends(get_current_user)
):
    if current_user.get("role") != "admin":
        raise HTTPException(status_code=403, detail="Admin access required")
    
    episode = await db.episodes.find_one({"id": episode_id}, {"_id": 0})
    if not episode:
        raise HTTPException(status_code=404, detail="Episode not found")
    
    ext = file.filename.split(".")[-1] if "." in file.filename else "mp4"
    storage_path = f"{APP_NAME}/episodes/{episode_id}.{ext}"
    data = await file.read()
    
    result = put_object(storage_path, data, file.content_type or "video/mp4")
    
    await db.episodes.update_one(
        {"id": episode_id},
        {"$set": {"video_path": result["path"]}}
    )
    
    return {"message": "Video uploaded successfully", "path": result["path"]}

@api_router.get("/episodes/{episode_id}/stream")
async def stream_episode(
    episode_id: str,
    current_user: dict = Depends(get_current_user)
):
    episode = await db.episodes.find_one({"id": episode_id}, {"_id": 0})
    if not episode or not episode.get("video_path"):
        raise HTTPException(status_code=404, detail="Episode video not found")
    
    try:
        data, content_type = get_object(episode["video_path"])
        return Response(content=data, media_type=content_type)
    except Exception as e:
        logger.error(f"Error streaming episode: {e}")
        raise HTTPException(status_code=500, detail="Error streaming episode")

# ============ Series Favorites ============
@api_router.post("/series/{series_id}/favorite")
async def add_series_to_favorites(series_id: str, current_user: dict = Depends(get_current_user)):
    series = await db.series.find_one({"id": series_id}, {"_id": 0})
    if not series:
        raise HTTPException(status_code=404, detail="Series not found")
    
    await db.users.update_one(
        {"id": current_user["id"]},
        {"$addToSet": {"series_favorites": series_id}}
    )
    return {"message": "Added to favorites"}

@api_router.delete("/series/{series_id}/favorite")
async def remove_series_from_favorites(series_id: str, current_user: dict = Depends(get_current_user)):
    await db.users.update_one(
        {"id": current_user["id"]},
        {"$pull": {"series_favorites": series_id}}
    )
    return {"message": "Removed from favorites"}

# ============ TMDb TV Import ============
async def _import_tmdb_series(tv_results, fetch_episodes=True):
    """Import list of TMDb TV results into DB. Also fetches season/episode details."""
    imported = 0
    skipped = 0
    episodes_added = 0
    
    for item in tv_results:
        tmdb_id = item.get("id")
        if not tmdb_id:
            continue
        
        existing = await db.series.find_one({"tmdb_id": tmdb_id}, {"_id": 0})
        if existing:
            skipped += 1
            continue
        
        # Fetch full TV details
        tv_details = tmdb_request(f"/tv/{tmdb_id}", {
            "language": "tr-TR",
            "append_to_response": "credits"
        })
        if not tv_details:
            continue
        
        genres = _translate_genres(tv_details.get("genres", []), is_tv=True)
        cast = [c.get("name") for c in tv_details.get("credits", {}).get("cast", [])[:10] if c.get("name")]
        
        series_id = str(uuid.uuid4())
        series_doc = {
            "id": series_id,
            "title": tv_details.get("name") or "Unknown",
            "tmdb_id": tmdb_id,
            "overview": tv_details.get("overview") or "",
            "genres": genres,
            "first_air_date": tv_details.get("first_air_date"),
            "rating": tv_details.get("vote_average"),
            "cast": cast,
            "poster_url": get_image_url(tv_details.get("poster_path"), "w500"),
            "backdrop_url": get_image_url(tv_details.get("backdrop_path"), "w1280"),
            "number_of_seasons": tv_details.get("number_of_seasons") or 0,
            "created_at": datetime.now(timezone.utc).isoformat()
        }
        
        await db.series.insert_one(series_doc)
        imported += 1
        
        # Fetch episodes for each season
        if fetch_episodes:
            seasons = tv_details.get("seasons", [])
            for season in seasons:
                season_num = season.get("season_number")
                # Skip specials (season 0)
                if season_num is None or season_num == 0:
                    continue
                
                season_details = tmdb_request(f"/tv/{tmdb_id}/season/{season_num}", {
                    "language": "tr-TR"
                })
                if not season_details:
                    continue
                
                for ep in season_details.get("episodes", []):
                    episode_doc = {
                        "id": str(uuid.uuid4()),
                        "series_id": series_id,
                        "season_number": season_num,
                        "episode_number": ep.get("episode_number") or 0,
                        "title": ep.get("name") or f"Bölüm {ep.get('episode_number', '?')}",
                        "overview": ep.get("overview") or "",
                        "runtime": ep.get("runtime"),
                        "air_date": ep.get("air_date"),
                        "still_url": get_image_url(ep.get("still_path"), "w500"),
                        "video_path": None,
                        "created_at": datetime.now(timezone.utc).isoformat()
                    }
                    await db.episodes.insert_one(episode_doc)
                    episodes_added += 1
    
    return imported, skipped, episodes_added

@api_router.post("/admin/tmdb/import-tv")
async def tmdb_import_tv(
    category: str = Query("popular", description="popular, top_rated, on_the_air, airing_today"),
    pages: int = Query(1, ge=1, le=20),
    fetch_episodes: bool = Query(True, description="Also fetch season/episode details"),
    current_user: dict = Depends(get_current_user)
):
    if current_user.get("role") != "admin":
        raise HTTPException(status_code=403, detail="Admin access required")
    
    if not TMDB_API_KEY:
        raise HTTPException(status_code=400, detail="TMDb API key gerekli")
    
    valid_categories = ["popular", "top_rated", "on_the_air", "airing_today"]
    if category not in valid_categories:
        raise HTTPException(status_code=400, detail=f"Kategori: {valid_categories}")
    
    total_imported = 0
    total_skipped = 0
    total_episodes = 0
    
    for page in range(1, pages + 1):
        data = tmdb_request(f"/tv/{category}", {"page": page, "language": "tr-TR"})
        if not data:
            break
        
        results = data.get("results", [])
        if not results:
            break
        
        imported, skipped, ep_count = await _import_tmdb_series(results, fetch_episodes=fetch_episodes)
        total_imported += imported
        total_skipped += skipped
        total_episodes += ep_count
    
    return {
        "message": "TV içe aktarma tamamlandı",
        "imported": total_imported,
        "skipped_duplicates": total_skipped,
        "episodes_added": total_episodes,
        "category": category,
        "pages": pages
    }

@api_router.post("/admin/cleanup-low-rated")
async def cleanup_low_rated(
    min_movie_rating: float = Query(7.0, ge=0, le=10),
    min_series_rating: float = Query(7.5, ge=0, le=10),
    current_user: dict = Depends(get_current_user)
):
    """Delete movies/series below quality threshold. Manual movies (no tmdb_id) are kept."""
    if current_user.get("role") != "admin":
        raise HTTPException(status_code=403, detail="Admin access required")
    
    # Delete low-rated movies (only TMDb ones, keep manual entries)
    movies_before = await db.movies.count_documents({})
    movie_result = await db.movies.delete_many({
        "tmdb_id": {"$ne": None},
        "$or": [
            {"rating": {"$lt": min_movie_rating}},
            {"rating": None}
        ]
    })
    movies_after = await db.movies.count_documents({})
    
    # Find low-rated series first (need their IDs to delete episodes)
    low_series = await db.series.find(
        {
            "tmdb_id": {"$ne": None},
            "$or": [
                {"rating": {"$lt": min_series_rating}},
                {"rating": None}
            ]
        },
        {"_id": 0, "id": 1}
    ).to_list(1000)
    
    series_ids_to_delete = [s["id"] for s in low_series]
    
    # Delete their episodes first
    episodes_deleted = 0
    if series_ids_to_delete:
        ep_result = await db.episodes.delete_many({"series_id": {"$in": series_ids_to_delete}})
        episodes_deleted = ep_result.deleted_count
    
    # Delete the series
    series_result = await db.series.delete_many({"id": {"$in": series_ids_to_delete}})
    
    series_after = await db.series.count_documents({})
    episodes_after = await db.episodes.count_documents({})
    
    return {
        "message": "Kalitesiz içerikler temizlendi",
        "movies_deleted": movie_result.deleted_count,
        "movies_remaining": movies_after,
        "series_deleted": series_result.deleted_count,
        "series_remaining": series_after,
        "episodes_deleted": episodes_deleted,
        "episodes_remaining": episodes_after,
        "min_movie_rating": min_movie_rating,
        "min_series_rating": min_series_rating
    }

# Include the router in the main app
app.include_router(api_router)

app.add_middleware(
    CORSMiddleware,
    allow_credentials=True,
    allow_origins=os.environ.get('CORS_ORIGINS', '*').split(','),
    allow_methods=["*"],
    allow_headers=["*"],
)

@app.on_event("startup")
async def startup():
    try:
        init_storage()
        logger.info("Storage initialized")
    except Exception as e:
        logger.error(f"Storage init failed: {e}")

@app.on_event("shutdown")
async def shutdown_db_client():
    client.close()
