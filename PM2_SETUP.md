# PM2 Setup - Python FastAPI Árfigyelő

## 🚀 Production környezet beállítása (Linux VPS)

### 1. Előfeltételek

```bash
# PM2 telepítése (ha még nincs)
npm install -g pm2

# Python virtual environment létrehozása
cd /var/www/dicemagic.hu/python-arfigyelo
python3 -m venv .venv

# Függőségek telepítése
source .venv/bin/activate
pip install -r requirements.txt
```

### 2. PM2 alkalmazás indítása

```bash
# Indítás
pm2 start ecosystem.config.js

# Auto-start beállítása (újraindítás után is fusson)
pm2 startup
pm2 save
```

### 3. PM2 kezelés

```bash
# Állapot ellenőrzése
pm2 list

# Logok megtekintése (real-time)
pm2 logs python-arfigyelo

# Logok fájlból
tail -f /var/log/pm2/python-arfigyelo-out.log
tail -f /var/log/pm2/python-arfigyelo-error.log

# Újraindítás (kód frissítés után)
pm2 restart python-arfigyelo

# Leállítás
pm2 stop python-arfigyelo

# Eltávolítás a PM2-ből
pm2 delete python-arfigyelo
```

### 4. Monitorozás

```bash
# Real-time monitoring
pm2 monit

# Web dashboard (opcionális)
pm2 plus  # regisztráció szükséges
```

## 🔧 Konfiguráció

### Port beállítása
- **Port:** 3031
- **Host:** 127.0.0.1 (csak localhost)
- **Konfig:** `ecosystem.config.js`

### .env fájl (PHP backend)
```env
PYTHON_API_URL=http://127.0.0.1:3031
```

### Nginx reverse proxy (opcionális - ha külső elérést is szeretnél)

```nginx
# /etc/nginx/sites-available/dicemagic.hu
location /api/python/ {
    proxy_pass http://127.0.0.1:3031/;
    proxy_http_version 1.1;
    proxy_set_header Upgrade $http_upgrade;
    proxy_set_header Connection 'upgrade';
    proxy_set_header Host $host;
    proxy_cache_bypass $http_upgrade;
}
```

Majd:
```bash
sudo nginx -t
sudo systemctl reload nginx
```

## 🐛 Troubleshooting

### Port már használatban

```bash
# Port ellenőrzése
sudo netstat -tulpn | grep 3031

# PM2 újraindítása
pm2 restart python-arfigyelo
```

### Memória probléma

```bash
# Max memória növelése
# ecosystem.config.js: max_memory_restart: '1G'
pm2 restart python-arfigyelo
```

### Python virtual environment nem található

```bash
cd /var/www/dicemagic.hu/python-arfigyelo
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
```

### PM2 logok telnek

```bash
# Logok törlése
pm2 flush

# Log rotation beállítása
pm2 install pm2-logrotate
pm2 set pm2-logrotate:max_size 10M
pm2 set pm2-logrotate:retain 7
```

## 📊 Teljesítmény

- **Memória használat:** ~100-200 MB
- **CPU:** 1 instance (single-threaded)
- **Válaszidő:** ~50-200ms (cache-el gyorsabb)
- **Cache:** 5 perc TTL (in-memory)

## 🔄 Deployment workflow

```bash
# Éles szerveren (VPS)
cd /var/www/dicemagic.hu/python-arfigyelo
git pull origin main
source .venv/bin/activate
pip install -r requirements.txt  # ha új függőség
pm2 restart python-arfigyelo
```

## ✅ Ellenőrzés

```bash
# API health check
curl http://127.0.0.1:3031/docs

# Teszt request
curl "http://127.0.0.1:3031/api/prices?cardName=test"

# PM2 status
pm2 status python-arfigyelo
```

## 📝 Log formátum

```
2026-05-04 15:30:45 +0200: INFO:     Started server process [12345]
2026-05-04 15:30:45 +0200: INFO:     Waiting for application startup.
2026-05-04 15:30:45 +0200: INFO:     Application startup complete.
2026-05-04 15:30:45 +0200: INFO:     Uvicorn running on http://127.0.0.1:3031
```
