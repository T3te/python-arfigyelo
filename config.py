"""
FastAPI alkalmazás konfiguráció és dokumentáció
"""

APP_TITLE = "HKK Price Aggregator & Metadata API"

APP_DESCRIPTION = """
## Magyar HKK (Hungarian Trading Card) árösszehasonlító és metadata API

### Funkciók:
- 🏪 **5 shop párhuzamos lekérdezése**: Sárkánykő, Libertan, GrandGames, NovaRoll TCG, Mulligan
- 🎴 **Változatok felismerése**: FOIL, FULL ART, GOLDEN, PROMO, EXTENDED ART
- 📊 **Automatikus metadata hozzáadás**: Típusok, színek, ritkaság, kiadások, szabály szöveg
- 🎯 **Pontos név párosítás**: Minden kártya a saját metadata-ját kapja
- ⚡ **Gyors async lekérdezés**: asyncio.gather használatával
- 🔄 **Automatikus token kezelés**: minden shophoz friss session
- 💾 **Intelligens cache**: 5 perc TTL az árakhoz és metadata-hoz

### Endpoint:
- **GET /api/prices**: Árak összehasonlítása 5 shopból + automatikus HKK metadata integráció

### Használat:
1. Add meg a kártya nevét a `/api/prices?cardName=...` endpoint-on
2. Az API lekérdezi az árakat mind az 5 shopból párhuzamosan
3. Automatikusan hozzáadja a HKK hivatalos metadata-t (pontos név párosítással)
4. Gyors válasz cache-el optimalizálva (5 perc)
"""

APP_VERSION = "0.2.0"

APP_CONTACT = {
    "name": "DiceMagic Support",
    "url": "https://dicemagic.hu",
}

# CORS beállítások
CORS_ORIGINS = [
    "https://dicemagic.hu",
    "http://localhost:3000",  # fejlesztéshez
    "http://127.0.0.1:8001",  # Swagger UI
    "null",  # file:// protokoll (lokális HTML fájlok)
]

# API válasz példák
PRICES_EXAMPLE = {
    "cardName": "A behemótok üvöltése",
    "results": [
        {
            "shop": "sarkanyko",
            "name": "A behemótok üvöltése",
            "originalName": "A behemótok üvöltése",
            "price": 1600,
            "currency": "HUF",
            "productUrl": "https://hkk.sarkanyko.hu/...",
            "imageUrl": "https://lapkereso.hkk.hu/HKKCardImage.php?cardID=11231",
            "shopImageUrl": "https://hkk.sarkanyko.hu/wp-content/uploads/...",
            "flags": [],
            "inStock": True,
            "cardId": 11231,
            "types": ["Azonnali", "reakció", "védekezés"],
            "colors": ["Sheran", "Nincs"],
            "rarity": "Ritka",
            "text": "Ha reakcióra játszod ki, kör végén húzz 1 lapot!...",
            "hkkUrl": "https://lapkereso.hkk.hu/lap/a_behemotok_uvoltese/11231"
        },
        {
            "shop": "libertan",
            "name": "A behemótok üvöltése",
            "originalName": "A behemótok üvöltése",
            "price": 1600,
            "currency": "HUF",
            "productUrl": "https://hkk.libertan.hu/...",
            "imageUrl": "https://lapkereso.hkk.hu/HKKCardImage.php?cardID=11231",
            "shopImageUrl": "https://hkk.libertan.hu/wp-content/uploads/...",
            "flags": [],
            "inStock": True,
            "cardId": 11231,
            "types": ["Azonnali", "reakció", "védekezés"],
            "colors": ["Sheran", "Nincs"],
            "rarity": "Ritka",
            "text": "Ha reakcióra játszod ki, kör végén húzz 1 lapot!...",
            "hkkUrl": "https://lapkereso.hkk.hu/lap/a_behemotok_uvoltese/11231"
        }
    ]
}

PRICES_ENDPOINT_DESCRIPTION = """
    Megadott kártyanevek alapján lekérdezi az összes shopot párhuzamosan és automatikusan 
    hozzáadja a HKK hivatalos metadata-t (típusok, színek, ritkaság, kép URL).
    
    **Párosítási logika**: Minden shop találathoz keresünk pontos név egyezést a HKK metadata-ban,
    így általános kifejezésekre (pl. "teknős") is minden kártya a saját metadata-ját kapja.
    
    **Válasz mezők**:
      - `shop`: shop azonosító (pl. 'sarkanyko', 'libertan')
      - `name`: kártya neve tisztítva (flag-ek nélkül)
      - `originalName`: eredeti név flag-ekkel
      - `price`: ár forintban
      - `currency`: pénznem (HUF)
      - `productUrl`: direkt link a termékhez
      - `imageUrl`: HKK hivatalos kártya kép (lapkereso.hkk.hu)
      - `shopImageUrl`: webshop saját termék képe
      - `flags`: speciális jelölők tömb (pl. ['FOIL', 'FULL ART'])
      - `inStock`: raktáron van-e (boolean)
      - `cardId`: HKK kártya ID (metadata)
      - `types`: kártya típusok listája (metadata)
      - `colors`: kártya színek listája (metadata)
      - `rarity`: ritkaság szöveg (metadata)
      - `text`: kártya szabályszövege (metadata)
      - `hkkUrl`: HKK adatbázis link (metadata)
    """
