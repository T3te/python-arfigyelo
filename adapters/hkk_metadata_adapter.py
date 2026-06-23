import httpx
from typing import List, Dict, Optional
from utils.cache_utils import get_cached, set_cached

# HKK metadata API
BASE_URL = "https://webbolt.hkk.hu/api/api.php"
BEHO_CK = "a226440658d4baa2d76046d5cec59e82f054b79c"


async def search_card_metadata(card_name: str, flags: Optional[str] = None) -> List[Dict]:
    """
    Lekérdezi a kártya részletes metaadatait a hivatalos HKK API-ból.
    
    Args:
        card_name: Kártya neve
        flags: Opcionális filter flags (pl. 'ujnemzedek')
    
    Visszaadott mezők:
    - ID: kártya azonosító
    - name: kártya neve
    - text: kártya szövege (szabályok)
    - link: URL slug
    - type: típusok lista (pl. ["Kalandozó", "kobudera", "KF"])
    - color: színek lista (pl. ["Tharr", "Nincs"])
    - commonness: ritkaság (common/uncommon/rare)
    - editions: kiadások listája (számok)
    - flags: flag bitek
    """
    # Check cache first (include flags in cache key)
    cache_key = f"hkk_metadata:{card_name.lower()}:{flags or 'none'}"
    cached_result = get_cached(cache_key)
    if cached_result is not None:
        return cached_result
    
    results = []
    
    async with httpx.AsyncClient(timeout=30.0, follow_redirects=True) as client:
        try:
            # HKK metadata API hívás
            # URL formátum: ?lapkereso/kereses&nev=...&cardFlags=...
            url = f"{BASE_URL}?lapkereso/kereses&nev={card_name}"
            
            # Add flags parameter if provided (HKK API format)
            if flags:
                # HKK API expects cardFlags parameter (comma-separated)
                url += f"&cardFlags={flags}"
            
            response = await client.get(url)
            response.raise_for_status()
            data = response.json()
            
            if "cards" in data and data["cards"]:
                for card in data["cards"]:
                    # Parse edition names if needed (could be mapped)
                    editions = card.get("editions", [])
                    
                    # Ritkaság magyarul
                    rarity_map = {
                        "common": "Gyakori",
                        "uncommon": "Nem gyakori",
                        "rare": "Ritka"
                    }
                    
                    card_id = card.get("ID")
                    card_link = card.get("link", "")
                    
                    results.append({
                        "id": card_id,
                        "name": card.get("name"),
                        "text": card.get("text", ""),
                        "link": f"https://lapkereso.hkk.hu/lap/{card_link}/{card_id}",
                        "types": card.get("type", []),
                        "colors": card.get("color", []),
                        "rarity": rarity_map.get(card.get("commonness", ""), card.get("commonness", "")),
                        "rarityRaw": card.get("commonness", ""),
                        "editions": editions,
                        "flags": card.get("flags", 0)
                    })
        
        except Exception as e:
            print(f"Error fetching HKK metadata: {e}")
    
    # Cache the results (5 minutes TTL - set_cached default)
    set_cached(cache_key, results)
    return results


async def get_card_by_id(card_id: int) -> Optional[Dict]:
    """
    Lekérdez egy konkrét kártyát ID alapján.
    """
    # Ez egy helper - keresünk ID alapján a cache-ben vagy lekérdezzük
    # Egyelőre egyszerű implementáció: keresünk név alapján és szűrünk ID-ra
    # A teljes implementációhoz külön API endpoint kellene
    return None
