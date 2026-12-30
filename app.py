#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
TubeGrab v2 — Téléchargeur YouTube (MP4 480p/720p/1080p + MP3)
Backend Flask + yt-dlp + ffmpeg — SANS AUCUNE LIMITE :
  - téléchargements illimités (pas de compteur, pas de plafond par jour)
  - 1080p inclus et illimité (pas de restriction premium)

Lancement :
    pip install -r requirements.txt
    python app.py
    puis ouvrir http://localhost:5000   (PAS le fichier index.html tout seul !)

Usage légal : uniquement pour un usage personnel et dans le respect
des droits d'auteur. Ne télécharge que des vidéos dont tu détiens
les droits ou qui sont libres de droits / sous licence Creative Commons.
"""

import os
import re
import shutil
import threading
import time
import uuid
from pathlib import Path

from flask import Flask, jsonify, request, send_file, send_from_directory

try:
    import yt_dlp
except ImportError:
    yt_dlp = None

# ffmpeg : fourni par imageio-ffmpeg (aucune install système requise)
FFMPEG_EXE = None
try:
    import imageio_ffmpeg
    FFMPEG_EXE = imageio_ffmpeg.get_ffmpeg_exe()
except Exception:
    FFMPEG_EXE = shutil.which("ffmpeg")

BASE_DIR = Path(__file__).resolve().parent
COOKIES_FILE = BASE_DIR / "cookies.txt"
DOWNLOAD_ROOT = BASE_DIR / "downloads"
DOWNLOAD_ROOT.mkdir(exist_ok=True)


def cleanup_old_downloads(max_age_sec: int = 3600):
    """Supprime les dossiers temporaires de plus d'1h."""
    try:
        now = time.time()
        for p in DOWNLOAD_ROOT.iterdir():
            if p.is_dir() and now - p.stat().st_mtime > max_age_sec:
                shutil.rmtree(p, ignore_errors=True)
    except Exception:
        pass


cleanup_old_downloads()

app = Flask(__name__, static_folder=str(BASE_DIR), static_url_path="")


# ---------------------------------------------------------------------------
# CORS + erreurs JSON (pour ne JAMAIS avoir "Method Not Allowed" en texte brut)
# ---------------------------------------------------------------------------

@app.after_request
def add_cors(resp):
    resp.headers["Access-Control-Allow-Origin"] = "*"
    resp.headers["Access-Control-Allow-Methods"] = "GET, POST, DELETE, OPTIONS"
    resp.headers["Access-Control-Allow-Headers"] = "Content-Type"
    resp.headers["Access-Control-Expose-Headers"] = "X-Filename, X-Quality, Content-Length"
    return resp


@app.route("/api/<path:_>", methods=["OPTIONS"])
def cors_preflight(_):
    return ("", 204)


@app.errorhandler(404)
def handle_404(e):
    return jsonify({"error": "Page introuvable. Vérifie l'adresse du site."}), 404


@app.errorhandler(405)
def handle_405(e):
    # Au lieu du texte brut "Method Not Allowed" qui casse le JS,
    # on renvoie toujours du JSON propre.
    return jsonify({
        "error": "Méthode non autorisée. Utilise le site via http://localhost:5000 "
                 "(lance d'abord : python app.py), pas le fichier HTML tout seul."
    }), 405


@app.errorhandler(500)
def handle_500(e):
    return jsonify({"error": "Erreur serveur. Réessaie dans un instant."}), 500


# ---------------------------------------------------------------------------
# Utilitaires
# ---------------------------------------------------------------------------

def is_valid_url(url: str) -> bool:
    if not url or not isinstance(url, str):
        return False
    url = url.strip()
    if not url.startswith(("http://", "https://")):
        return False
    return len(url) < 2048


def sanitize_filename(name: str, max_len: int = 100) -> str:
    name = (name or "video").strip()
    name = re.sub(r'[\\/:*?"<>|\n\r\t]+', "_", name)
    name = re.sub(r"\s+", " ", name).strip(" .")
    return (name[:max_len] or "video")


def friendly_error(raw: str) -> str:
    raw = raw or "Erreur inconnue"
    low = raw.lower()
    if "sign in to confirm" in low or "not a bot" in low:
        return (
            "YouTube bloque la demande (« Sign in to confirm you're not a bot »). "
            "C'est normal sur un serveur / une IP cloud. Solution : ajoute ton fichier "
            "cookies.txt via le bouton « Cookies » en haut du site, puis réessaie. "
            "En local sur ton PC, ça marche souvent sans cookies."
        )
    if "private video" in low or "video unavailable" in low or "removed" in low:
        return "Cette vidéo est privée, supprimée ou indisponible."
    if "age" in low and "confirm" in low:
        return "Cette vidéo est restreinte par âge. Ajoute ton cookies.txt pour continuer."
    if "unsupported url" in low:
        return "Lien non pris en charge. Colle un lien YouTube valide (youtube.com/watch ou youtu.be)."
    if "playlist" in low:
        return "Les playlists ne sont pas prises en charge : colle le lien d'une vidéo unique."
    return raw[:500]


def base_ydl_opts(extra=None):
    opts = {
        "quiet": True,
        "no_warnings": True,
        "noplaylist": True,
        "socket_timeout": 30,
        "retries": 3,
        "fragment_retries": 3,
    }
    if FFMPEG_EXE:
        opts["ffmpeg_location"] = FFMPEG_EXE
    if COOKIES_FILE.exists() and COOKIES_FILE.stat().st_size > 0:
        opts["cookiefile"] = str(COOKIES_FILE)
    if extra:
        opts.update(extra)
    return opts


def format_duration(sec):
    if not sec:
        return None
    sec = int(sec)
    h, r = divmod(sec, 3600)
    m, s = divmod(r, 60)
    return f"{h}:{m:02d}:{s:02d}" if h else f"{m}:{s:02d}"


def best_size_for_height(formats, height):
    candidates = []
    for f in formats or []:
        h = f.get("height") or 0
        size = f.get("filesize") or f.get("filesize_approx") or 0
        if h and h <= height and size:
            candidates.append(size)
    return max(candidates) if candidates else None


def get_param(name, default=""):
    """Lit un paramètre depuis JSON (POST) ou query string (GET)."""
    if request.is_json:
        data = request.get_json(silent=True) or {}
        if data.get(name):
            return str(data.get(name)).strip()
    return (request.args.get(name) or default).strip()


# ---------------------------------------------------------------------------
# Routes pages
# ---------------------------------------------------------------------------

@app.get("/")
def index():
    return send_from_directory(str(BASE_DIR), "index.html")


def ytdlp_version():
    if not yt_dlp:
        return None
    try:
        from yt_dlp.version import __version__ as v
        return v
    except Exception:
        return getattr(yt_dlp, "__version__", None)


@app.get("/api/health")
def health():
    return jsonify({
        "status": "ok",
        "yt_dlp": ytdlp_version(),
        "ffmpeg": bool(FFMPEG_EXE),
        "cookies": COOKIES_FILE.exists() and COOKIES_FILE.stat().st_size > 0,
        "limits": {"daily_download_limit": None, "hd_1080p_limit": None},  # illimité
    })


# ---------------------------------------------------------------------------
# Cookies (optionnel)
# ---------------------------------------------------------------------------

@app.get("/api/cookies")
def get_cookies_status():
    has = COOKIES_FILE.exists() and COOKIES_FILE.stat().st_size > 0
    return jsonify({"has_cookies": bool(has)})


@app.post("/api/cookies")
def save_cookies():
    data = request.get_json(silent=True) or {}
    text = (data.get("cookies") or "").strip()
    if not text:
        return jsonify({"error": "Colle le contenu de ton cookies.txt"}), 400
    if "# Netscape HTTP Cookie File" not in text and "youtube.com" not in text:
        return jsonify({
            "error": "Ce ne ressemble pas à un cookies.txt valide. "
                     "Exporte-le avec l'extension « Get cookies.txt LOCALLY »."
        }), 400
    COOKIES_FILE.write_text(text, encoding="utf-8")
    return jsonify({"ok": True, "has_cookies": True})


@app.delete("/api/cookies")
def delete_cookies():
    try:
        if COOKIES_FILE.exists():
            COOKIES_FILE.unlink()
    except Exception:
        pass
    return jsonify({"ok": True, "has_cookies": False})


# ---------------------------------------------------------------------------
# Infos vidéo — POST et GET acceptés (GET = secours si POST bloqué)
# ---------------------------------------------------------------------------

@app.route("/api/info", methods=["POST", "GET"])
def video_info():
    if yt_dlp is None:
        return jsonify({"error": "yt-dlp n'est pas installé. Lance : pip install -r requirements.txt"}), 500

    url = get_param("url")
    if not is_valid_url(url):
        return jsonify({"error": "Colle un lien valide (ex : https://www.youtube.com/watch?v=...)"}), 400

    try:
        with yt_dlp.YoutubeDL(base_ydl_opts({"skip_download": True})) as ydl:
            info = ydl.extract_info(url, download=False)
    except Exception as e:
        return jsonify({"error": friendly_error(str(e))}), 400

    if not info or info.get("_type") == "playlist":
        return jsonify({"error": "Les playlists ne sont pas prises en charge : colle le lien d'une vidéo unique."}), 400

    formats = info.get("formats") or []
    heights = sorted({f.get("height") for f in formats if f.get("height")}, reverse=True)

    return jsonify({
        "id": info.get("id"),
        "title": info.get("title") or "Sans titre",
        "thumbnail": info.get("thumbnail"),
        "uploader": info.get("uploader") or info.get("channel") or "Inconnu",
        "channel": info.get("channel") or info.get("uploader") or "Inconnu",
        "duration": info.get("duration"),
        "duration_str": format_duration(info.get("duration")),
        "view_count": info.get("view_count"),
        "upload_date": info.get("upload_date"),
        "webpage_url": info.get("webpage_url") or url,
        "ext": info.get("ext"),
        "heights": heights,
        "sizes": {
            "1080": best_size_for_height(formats, 1080),
            "720": best_size_for_height(formats, 720),
            "480": best_size_for_height(formats, 480),
            "360": best_size_for_height(formats, 360),
        },
    })


# ---------------------------------------------------------------------------
# Téléchargement — POST et GET acceptés. AUCUNE LIMITE.
# ---------------------------------------------------------------------------

QUALITY_FORMATS = {
    "1080p": "bestvideo[height<=1080]+bestaudio/best[height<=1080]/best",
    "720p": "bestvideo[height<=720]+bestaudio/best[height<=720]/best",
    "480p": "bestvideo[height<=480]+bestaudio/best[height<=480]/best",
    "360p": "bestvideo[height<=360]+bestaudio/best[height<=360]/best",
    "best": "bestvideo+bestaudio/best",
    "mp3": "bestaudio/best",
}


@app.route("/api/download", methods=["POST", "GET"])
def download():
    if yt_dlp is None:
        return jsonify({"error": "yt-dlp n'est pas installé. Lance : pip install -r requirements.txt"}), 500

    url = get_param("url")
    quality = get_param("quality", "720p").lower()
    if quality not in QUALITY_FORMATS:
        quality = "720p"
    if not is_valid_url(url):
        return jsonify({"error": "Lien invalide."}), 400

    # NOTE : aucune limite de téléchargements, aucune limite 1080p.
    job_id = uuid.uuid4().hex[:12]
    job_dir = DOWNLOAD_ROOT / job_id
    job_dir.mkdir(parents=True, exist_ok=True)

    is_mp3 = quality == "mp3"
    opts = base_ydl_opts({
        "format": QUALITY_FORMATS[quality],
        "outtmpl": str(job_dir / "%(title)s.%(ext)s"),
        "merge_output_format": "mp4",
        "noplaylist": True,
    })
    if is_mp3:
        opts["postprocessors"] = [{
            "key": "FFmpegExtractAudio",
            "preferredcodec": "mp3",
            "preferredquality": "192",
        }]
        opts["keepvideo"] = False

    try:
        with yt_dlp.YoutubeDL(opts) as ydl:
            ydl.download([url])
    except Exception as e:
        shutil.rmtree(job_dir, ignore_errors=True)
        return jsonify({"error": friendly_error(str(e))}), 400

    files = [p for p in job_dir.iterdir() if p.is_file()]
    if not files:
        shutil.rmtree(job_dir, ignore_errors=True)
        return jsonify({"error": "Le téléchargement a échoué : aucun fichier produit."}), 500

    target = max(files, key=lambda p: p.stat().st_size)
    title = sanitize_filename(target.stem)
    download_name = f"{title}.{target.suffix.lstrip('.')}"
    mimetype = "audio/mpeg" if target.suffix.lower() == ".mp3" else "video/mp4"

    resp = send_file(
        str(target),
        as_attachment=True,
        download_name=download_name,
        mimetype=mimetype,
        conditional=True,
    )

    def _cleanup(path=str(job_dir)):
        time.sleep(2)
        shutil.rmtree(path, ignore_errors=True)

    try:
        resp.call_on_close(lambda: threading.Thread(target=_cleanup, daemon=True).start())
    except Exception:
        threading.Thread(target=_cleanup, daemon=True).start()

    resp.headers["X-Quality"] = quality
    resp.headers["X-Filename"] = download_name
    return resp


# ---------------------------------------------------------------------------
# Lancement
# ---------------------------------------------------------------------------

if __name__ == "__main__":
    port = int(os.environ.get("PORT", "5000"))
    print(f"\n▶  TubeGrab v2 démarré → http://localhost:{port}\n")
    print(f"   yt-dlp : {ytdlp_version() or 'non installé'}")
    print(f"   ffmpeg : {FFMPEG_EXE or 'non trouvé'}")
    print(f"   cookies.txt : {'présent' if COOKIES_FILE.exists() else 'absent (optionnel)'}")
    print(f"   Limites : AUCUNE (téléchargements illimités, 1080p illimité)\n")
    app.run(host="0.0.0.0", port=port, debug=False, threaded=True)
