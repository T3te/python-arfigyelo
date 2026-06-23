# grandgames_adapter.py
import re
import time
from typing import Optional, List, Dict
import httpx
from utils.common_utils import extract_flags, normalize_name
from utils.cache_utils import get_cached, set_cached

BASE_URL = "https://grandgames.hu"
SEARCH_URL = BASE_URL + "/webshop/products/autoComplete"


def parse_price(price_html: str) -> Optional[int]:
    """
    Kiszedi az árat a HTML-ből.
    Példa: '<b class="text-accent">1 200.- Ft</b><br><small>5 db</small>'
    """
    # Eltávolítjuk a HTML tageket
    clean = re.sub(r'<[^>]+>', '', price_html)
    # Keresünk egy számot ami "Ft" előtt van
    # Formátumok: "1 200.- Ft", "500.- Ft", stb.
    match = re.search(r'([\d\s]+)[\.\-\s]*Ft', clean)
    if match:
        # Eltávolítjuk a szóközöket és pont/kötőjelet
        price_str = match.group(1).replace(' ', '').replace('.', '').replace('-', '')
        return int(price_str) if price_str else None
    return None


def parse_stock(price_html: str) -> bool:
    """
    Ellenőrzi hogy van-e raktáron.
    Ha van "db" szöveg, akkor van készlet.
    """
    return 'db' in price_html.lower()


async def get_price_from_grandgames(card_name: str) -> List[Dict]:
    """
    Lekérdezi a GrandGames autocomplete API-t.
    Cache-eli az eredményeket 5 percre.
    """
    # Cache kulcs
    cache_key = f"grandgames:{normalize_name(card_name)}"
    cached_result = get_cached(cache_key, ttl=300)
    if cached_result is not None:
        return cached_result
    
    timeout = httpx.Timeout(10.0, connect=10.0)
    async with httpx.AsyncClient(timeout=timeout, follow_redirects=True) as client:
        try:
            params = {"term": card_name}
            resp = await client.get(SEARCH_URL, params=params)
            resp.raise_for_status()
            
            # JSON parse
            data = resp.json()
            
            if not isinstance(data, list):
                return []
            
            # Minden találatot feldolgozunk
            matches = []
            target = normalize_name(card_name)
            
            for item in data:
                item_name = item.get("value", "")
                if not item_name:
                    continue
                
                # Ellenőrizzük hogy match-el-e
                normalized = normalize_name(item_name)
                if target not in normalized and normalized != target:
                    continue
                
                # Ár kiszedése
                price_html = item.get("price", "")
                price = parse_price(price_html)
                in_stock = parse_stock(price_html)
                
                if price is None:
                    continue
                
                # Flag-ek felismerése
                clean_name, flags = extract_flags(item_name)
                
                # Termék URL összeállítása
                product_id = item.get("id", "")
                product_url = f"{BASE_URL}/webshop/products/view/pid:{product_id}" if product_id else ""
                
                # Kép URL
                image_path = item.get("image", "")
                image_url = f"{BASE_URL}{image_path}" if image_path else ""
                
                matches.append({
                    "shop": "grandgames",
                    "name": clean_name,
                    "originalName": item_name,
                    "flags": flags,
                    "price": price,
                    "currency": "HUF",
                    "productUrl": product_url,
                    "imageUrl": image_url,
                    "inStock": in_stock,
                })
            
            # Cache-eljük az eredményt
            set_cached(cache_key, matches)
            
            return matches
            
        except Exception as e:
            print(f"GrandGames error: {e}")
            return []
