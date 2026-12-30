# ▶ TubeGrab — Téléchargeur YouTube MP4 & MP3

Ton propre site pour télécharger des vidéos **juste avec un lien** :
**MP4 1080p / 720p / 480p / 360p** et **MP3 audio** — **sans aucune limite**
(pas de limite de 10 téléchargements, 1080p inclus sans limite).

---

## 🚀 Lancer sur ton PC

```bash
pip install -r requirements.txt
python app.py
```
Puis ouvre **http://localhost:5000**

> ⚠️ Ouvre toujours `http://localhost:5000`, **jamais** le fichier `index.html` tout seul
> (double-clic, aperçu, Google Drive…) — sinon tu verras « Method Not Allowed ».

---

## 🐙 Mettre les fichiers sur GitHub (méthode facile, sans terminal)

### Étape 1 — Créer le dépôt
1. Va sur https://github.com et connecte-toi (crée un compte si besoin)
2. Clique sur **+** (en haut à droite) → **New repository**
3. Nom : `tubegrab` → clique sur **Create repository**

### Étape 2 — Uploader les fichiers
1. Sur la page du dépôt, clique sur **uploading an existing file**
2. Glisse-dépose ces fichiers : `app.py`, `index.html`, `requirements.txt`, `README.md`, `.gitignore`, `render.yaml`, `Procfile`
3. Clique sur **Commit changes**

✅ Ton code est sur GitHub !

> 💡 Astuce : le fichier `youtube-downloader.zip` contient déjà tous les fichiers.
> Décompresse-le, puis uploade son contenu.

---

## 🌐 Héberger le site gratuitement (Render.com)

Render lit automatiquement ton dépôt GitHub et met le site en ligne.

### Étape 1 — Créer le compte Render
1. Va sur https://render.com → **Sign Up** → **Continue with GitHub**

### Étape 2 — Créer le service
1. Clique sur **New +** → **Web Service**
2. Choisis ton dépôt `tubegrab` → **Connect**
3. Remplis :
   - **Name** : `tubegrab`
   - **Runtime** : `Python`
   - **Build Command** : `pip install -r requirements.txt`
   - **Start Command** : `python app.py`
4. Clique sur **Create Web Service**

### Étape 3 — Attendre
- Render installe les dépendances (2-3 minutes)
- Tu obtiens ton adresse : `https://tubegrab.onrender.com` 🎉

> ⏰ **Normal :** le plan gratuit « dort » après 15 min sans visite.
> La première visite après le réveil prend ~50 secondes. C'est normal.

### Autres hébergeurs gratuits possibles
- **Railway** (https://railway.app) : New Project → Deploy from GitHub → Start : `python app.py`
- **Fly.io** (https://fly.io) : plus technique, pour utilisateurs avancés
- ❌ **Netlify / Vercel ne marchent pas** : ce site a besoin d'un serveur Python
  (yt-dlp + ffmpeg), pas d'un site statique.

---

## 🍪 Si YouTube affiche « Sign in to confirm you're not a bot »

Normal sur un serveur cloud (Render, etc.). Sur ton PC à la maison, ça marche souvent sans rien faire.

Pour le site hébergé, ajoute tes cookies :
1. Installe l'extension **« Get cookies.txt LOCALLY »** (Chrome / Firefox)
2. Va sur [youtube.com](https://www.youtube.com) et connecte-toi
3. Clique sur l'extension → **Export** → copie tout le contenu
4. Sur ton site, clique sur **Cookies.txt** (en haut) → colle → **Enregistrer**

> ⚠️ Tes cookies = accès à ton compte. Ne les partage jamais, ne les mets **jamais** sur GitHub.

---

## 📁 Structure du projet

```
youtube-downloader/
├── app.py            ← Backend Flask (API info + téléchargement, sans limite)
├── index.html        ← Interface du site
├── requirements.txt  ← Dépendances Python
├── render.yaml       ← Config Render.com (déploiement auto)
├── Procfile          ← Config Railway / Heroku
├── .gitignore        ← Protège cookies.txt et les fichiers temporaires
├── README.md         ← Ce fichier
└── downloads/        ← Fichiers temporaires (nettoyés automatiquement)
```

---

## 🔧 Technique (pour info)

| Étape | Outil |
|---|---|
| Infos de la vidéo | `yt-dlp` |
| MP4 1080p/720p/480p | `yt-dlp` + ffmpeg (fusion vidéo+audio) |
| MP3 192 kbps | `yt-dlp` + ffmpeg |
| Interface | HTML/CSS/JS vanilla |
| Serveur | Flask (Python) — lit la variable `PORT` (Render/Railway) |

Supporte aussi TikTok, Instagram, Facebook, Vimeo, SoundCloud… (1000+ sites via yt-dlp).

---

## ⚖️ Avertissement légal

Usage **personnel** uniquement, dans le respect des droits d'auteur.
Télécharge uniquement des vidéos dont tu détiens les droits, libres de droits,
sous licence Creative Commons, ou avec l'autorisation de l'auteur.
YouTube est une marque de Google LLC. Projet non affilié à YouTube/Google.

Bon téléchargement ! 🎬
