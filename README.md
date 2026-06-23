# HKK Árfigyelő & Metadata API

Magyar HKK (Hungarian Kártyakollekció) Trading Card árösszehasonlító és metadata szolgáltatás FastAPI backend-del.

## 📁 Projekt Struktúra

```
python-arfigyelo/
├── adapters/              # Shop és metadata adapter modulok
│   ├── __init__.py
│   ├── sarkanyko_adapter.py    # Sárkánykő HKK shop
│   ├── libertan_adapter.py     # Libertan HKK shop
│   ├── grandgames_adapter.py   # GrandGames shop
│   ├── novaroll_adapter.py     # NovaRoll TCG shop
│   ├── mulligan_adapter.py     # Mulligan.hu shop
│   └── hkk_metadata_adapter.py # HKK hivatalos metadata API
├── utils/                 # Közös segédfüggvények
│   ├── __init__.py
│   ├── common_utils.py         # Flag kezelés, név normalizálás
│   └── cache_utils.py          # Memory cache (5 perc TTL)
├── tests/                 # Tesztek
│   ├── test_all_shops.py       # Mind az 5 shop összehasonlítása
│   ├── test_api.py             # API endpoint tesztek
│   ├── test_flags.py           # Flag felismerés logika
│   └── test_performance.py     # Cache teljesítmény benchmark
├── main.py               # FastAPI alkalmazás
├── requirements.txt      # Függőségek
├── test_frontend.html    # Frontend teszt oldal
└── README.md            # Ez a fájl
```

## 🚀 Telepítés

```powershell
# Virtual environment létrehozása
python -m venv .venv

# Aktiválás
.venv\Scripts\Activate.ps1

# Függőségek telepítése
pip install -r requirements.txt
```

## ▶️ Futtatás

### Fejlesztői mód (lokális, Windows/Linux)

```bash
# Virtual environment aktiválása
source .venv/bin/activate  # Linux/Mac
# vagy
.venv\Scripts\Activate.ps1  # Windows PowerShell

# API indítása
python -m uvicorn main:app --host 127.0.0.1 --port 3031 --reload
```

### Production (PM2 - Linux szerver)

```bash
# PM2-vel indítás
pm2 start ecosystem.config.js

# PM2 kezelés
pm2 list                    # Futó alkalmazások listája
pm2 logs python-arfigyelo   # Logok megtekintése
pm2 restart python-arfigyelo
pm2 stop python-arfigyelo
pm2 delete python-arfigyelo
```

API dokumentáció: http://127.0.0.1:3031/docs

## 🧪 Tesztelés

```powershell
# Mind az 5 shop tesztelése
python tests\test_all_shops.py

# API tesztek
python tests\test_api.py

# Flag felismerés tesztelése
python tests\test_flags.py

# Cache teljesítmény benchmark
python tests\test_performance.py
```

## 📡 API Használat

### 1. Kártya árak lekérdezése (automatikus metadata)

```http
GET /api/prices?cardName=Császári+kínmester
GET /api/prices?cardName=Császári+kínmester&flags=ujnemzedek
```

**Funkció**: Lekérdezi az árakat mind az 5 shopból + automatikusan hozzáadja a HKK metadata-t

**Paraméterek:**
- `cardName` (kötelező): Keresett kártya neve
- `flags` (opcionális): HKK API filter flags (pl. `ujnemzedek`) - átadódik a metadata keresésnek

**Válasz:**
```json
{
  "cardName": "Császári kínmester",
  "results": [
    {
      "shop": "libertan",
      "name": "Császári kínmester (2023)",
      "originalName": "Császári kínmester (2023)",
      "flags": [],
      "price": 600,
      "currency": "HUF",
      "productUrl": "https://hkk.libertan.hu/...",
      "imageUrl": "https://lapkereso.hkk.hu/HKKCardImage.php?cardID=10258",
      "shopImageUrl": "https://hkk.libertan.hu/wp-content/uploads/...",
      "inStock": true,
      "cardId": 10258,
      "types": ["Lény", "thargodan", "KF"],
      "colors": ["Chara-din", "Nincs"],
      "rarity": "Nem gyakori",
      "text": "Áldozd fel: megakadályoz egy varázslatot...",
      "hkkUrl": "https://webbolt.hkk.hu/lapok/csaszari_kinmester"
    },
    {
      "shop": "sarkanyko",
      "name": "Császári kínmester",
      "originalName": "Császári kínmester",
      "flags": [],
      "price": 1000,
      "currency": "HUF",
      "productUrl": "https://hkk.sarkanyko.hu/...",
      "imageUrl": "https://lapkereso.hkk.hu/HKKCardImage.php?cardID=10258",
      "shopImageUrl": "https://hkk.sarkanyko.hu/wp-content/uploads/...",
      "inStock": true,
      "cardId": 10258,
      "types": ["Lény", "thargodan", "KF"],
      "colors": ["Chara-din", "Nincs"],
      "rarity": "Nem gyakori",
      "text": "Áldozd fel: megakadályoz egy varázslatot...",
      "hkkUrl": "https://webbolt.hkk.hu/lapok/csaszari_kinmester"
    }
  ]
}
```

### 2. Csoportosított árak variant szerint

```http
GET /api/grouped-prices?cardName=Fehér+holló
GET /api/grouped-prices?cardName=Fehér+holló&flags=ujnemzedek
```

**Funkció**: Csoportosítja az árakat név és variant szerint (GOLDEN > FULL-ART > FOIL > Sima)

**Paraméterek:**
- `cardName` (kötelező): Keresett kártya neve
- `flags` (opcionális): HKK API filter flags (pl. `ujnemzedek`)

**Válasz:**
```json
{
  "cardName": "Fehér holló",
  "groups": [
    {
      "variant": "GOLDEN",
      "cardName": "fehér holló",
      "items": [...],
      "minPrice": 25000,
      "maxPrice": 25000,
      "shopCount": 1
    },
    {
      "variant": "Sima",
      "cardName": "fehér holló",
      "items": [...],
      "minPrice": 600,
      "maxPrice": 1200,
      "shopCount": 4
    }
  ],
  "totalResults": 5,
  "totalGroups": 2
}
```

### 3. Csak metadata lekérdezése

```http
GET /api/metadata?cardName=Erdauin+Csillaga
```

**Válasz:**
```json
{
  "cardName": "Erdauin Csillaga",
  "results": [
    {
      "id": 10236,
      "name": "Erdauin Csillaga",
      "text": "Nem lehet rá reagálni és hatni 2021-es vagy régebbi lappal...",
      "link": "https://webbolt.hkk.hu/lapok/erdauin_csillaga",
      "types": ["Építmény", "hajó", "repül"],
      "colors": ["Raia", "Nincs"],
      "rarity": "Ritka",
      "rarityRaw": 5,
      "editions": [227],
      "flags": 0
    }
  ]
}
```

### 4. Képek a válaszban

- **`imageUrl`**: HKK hivatalos kártya kép
  - Sima: `https://lapkereso.hkk.hu/HKKCardImage.php?cardID=10258`
  - FULL ART/GOLDEN: `...?cardID=10258&masodlagos=1`
- **`shopImageUrl`**: Webshop saját termék képe (ha van)

## ✨ Funkciók

### Árlekérdezés
- ✅ **5 shop párhuzamos lekérdezése**: Sárkánykő, Libertan, GrandGames, NovaRoll TCG, Mulligan.hu
- ✅ **Memory cache**: 5 perces TTL, ~1782x gyorsabb cache találat esetén
- ✅ **Flag kezelés**: FOIL, FULL ART, GOLDEN, PROMO, EXTENDED ART felismerés
- ✅ **Több változat támogatása**: Sima + speciális kiadások
- ✅ **Árösszehasonlítás**: Automatikus legolcsóbb ár keresés
- ✅ **Raktárkészlet info**: In stock jelzés
- ✅ **Párhuzamos scraping**: NovaRoll termékoldal párhuzamos lekérdezés

### Metadata szolgáltatás
- ✅ **HKK hivatalos API integráció**: webbolt.hkk.hu metadata lekérdezés
- ✅ **Automatikus kép URL**: HKK lapkereso.hkk.hu hivatalos kártya képek
- ✅ **Speciális verziók**: FULL ART, GOLDEN → `masodlagos=1` paraméter
- ✅ **Kártya részletek**: Típusok, színek, ritkaság, szabályszöveg
- ✅ **Két kép forrás**: `imageUrl` (HKK hivatalos) + `shopImageUrl` (webshop saját)
- ✅ **Automatikus felokosítás**: Árlekérdezés + metadata egyetlen endpoint-ban

### Technikai
- ✅ **CORS támogatás**: Frontend integráció (file://, localhost)
- ✅ **Session kezelés**: Automatikus token frissítés
- ✅ **FastAPI Swagger**: Interaktív API dokumentáció

## 🛠️ Technológiák

- **FastAPI**: Modern, gyors Python web framework
- **httpx**: Aszinkron HTTP kliens
- **uvicorn**: ASGI szerver
- **Python 3.11+**: Type hints, async/await

## 📊 Példa Eredmények

### "Erdauin Csillaga" árak:

| Shop | Sima | FULL ART |
|------|------|----------|
| Sárkánykő | 600 Ft | - |
| Libertan | 600 Ft | - |
| GrandGames | 600 Ft | - |
| NovaRoll TCG | - | - |
| Mulligan.hu | **600 Ft** ⭐ | 3,000 Ft |

### Teljesítmény (Cache):

- **1. lekérdezés** (nincs cache): ~1.78s
- **2. lekérdezés** (cache találat): ~0.001s
- **Gyorsulás**: **1782x** ⚡

## 🔧 Konfigurá ció

### CORS beállítások (`main.py`)

```python
allow_origins=[
    "https://dicemagic.hu",
    "http://localhost:3000",
    "http://127.0.0.1:8001",  # Swagger UI
    "null",  # file:// protokoll (lokális HTML tesztek)
]
```

### Frontend teszt

Nyisd meg böngészőben a `test_frontend.html` fájlt vagy:
```
http://127.0.0.1:8001/docs
```

### Új shop hozzáadása

1. Hozz létre új adapter fájlt: `adapters/ujshop_adapter.py`
2. Implementáld a `get_price_from_ujshop()` függvényt
3. Add hozzá az `adapters/__init__.py`-hoz
4. Frissítsd a `main.py` párhuzamos lekérdezését

## 📝 Licenc

MIT License
#   p y t h o n - a r f i g y e l o  
 