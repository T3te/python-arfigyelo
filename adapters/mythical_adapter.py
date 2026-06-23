"""
Mythical Markets (mythicalmarkets.com) adapter
WordPress + WooCommerce alapú webshop
"""
import httpx
import re
from typing import List, Dict, Optional
from utils.common_utils import normalize_name

# Cache az ismétlődő lekérdezések elkerülésére
_cache = {}
_cache_ttl = 300  # 5 perc

async def get_price_from_mythical(card_name: str) -> List[Dict]:
    """
    Mythical Markets árlekérdezés WordPress REST API-n keresztül
    
    1. Search API: termék keresés
    2. WooCommerce REST API: termék részletek (ár, raktár)
    """
    import time
    cache_key = f"mythical_{card_name}"
    now = time.time()
    
    # Cache ellenőrzés
    if cache_key in _cache:
        cached_data, cached_time = _cache[cache_key]
        if now - cached_time < _cache_ttl:
            return cached_data
    
    results = []
    
    try:
        async with httpx.AsyncClient(timeout=10.0) as client:
            # 1. WordPress Search API - termékek keresése
            search_url = "https://mythicalmarkets.com/wp-json/wp/v2/search"
            params = {
                "ct_live_search": "true",
                "type": "post",
                "subtype[]": "product",
                "per_page": "20",
                "search": card_name
            }
            
            response = await client.get(search_url, params=params)
            response.raise_for_status()
            products = response.json()
            
            if not products:
                _cache[cache_key] = (results, now)
                return results
            
            # 2. Minden termékhez lekérjük a WooCommerce adatokat
            for product in products:
                product_id = product.get("id")
                title = product.get("title", "")
                product_url = product.get("url", "")
                
                # Kép URL kinyerése
                image_url = None
                if "ct_featured_media" in product:
                    image_url = product["ct_featured_media"].get("source_url")
                
                # WooCommerce REST API endpoint - termék részletek
                # Sajnos a nyilvános REST API nem mindig elérhető, próbáljuk
                try:
                    wc_url = f"https://mythicalmarkets.com/wp-json/wc/store/products/{product_id}"
                    wc_response = await client.get(wc_url)
                    
                    if wc_response.status_code == 200:
                        wc_data = wc_response.json()
                        
                        # Ár kinyerése (WooCommerce formátum)
                        price_html = wc_data.get("prices", {}).get("price", "0")
                        # Az ár általában integer formában jön (fillérben), osztani kell 100-zal
                        price = int(price_html) / 100 if price_html else 0
                        
                        # Raktárkészlet
                        in_stock = wc_data.get("is_in_stock", False)
                        
                    else:
                        # Ha nincs WooCommerce API, próbáljuk HTML scraping-gel (fallback)
                        # Egyelőre árat 0-ra állítjuk
                        price = 0
                        in_stock = True
                
                except Exception:
                    # Ha WooCommerce API nem elérhető, árat nem tudunk meghatározni
                    price = 0
                    in_stock = True
                
                #Flags detektálása a címből
                flags = []
                title_upper = title.upper()
                if "FOIL" in title_upper:
                    flags.append("FOIL")
                if "GOLDEN" in title_upper:
                    flags.append("GOLDEN")
                if "FULL-ART" in title_upper or "FULL ART" in title_upper or "FULLART" in title_upper:
                    flags.append("FULL-ART")
                if "PROMO" in title_upper:
                    flags.append("PROMO")
                if "EXTENDED-ART" in title_upper or "EXTENDED ART" in title_upper:
                    flags.append("EXTENDED-ART")
                
                # Kártyanév tisztítása (évszám, flags eltávolítása)
                clean_name = title
                # Évszám eltávolítása (pl. "(2025)")
                clean_name = re.sub(r'\s*\(\d{4}\)\s*', ' ', clean_name)
                # HTML entitások dekódolása (&# kódok)
                clean_name = re.sub(r'&#\d+;', '', clean_name)
                # Extra szóközök eltávolítása
                clean_name = ' '.join(clean_name.split())
                clean_name = clean_name.strip()
                
                # Név alapú szűrés - csak akkor adjuk hozzá, ha releváns
                search_term_normalized = normalize_name(card_name)
                name_normalized = normalize_name(clean_name)
                
                # Ha a keresett kifejezés nincs benne a névben, kihagyjuk
                if search_term_normalized not in name_normalized and name_normalized not in search_term_normalized:
                    continue
                
                result = {
                    "shop": "Mythical Markets",
                    "name": clean_name,
                    "originalName": title,
                    "price": int(price) if price > 0 else 0,  # Ft-ra konvertálás
                    "currency": "HUF",
                    "productUrl": product_url,
                    "imageUrl": image_url,
                    "flags": flags,
                    "inStock": in_stock
                }
                
                # Csak akkor adjuk hozzá, ha van ár
                if result["price"] > 0:
                    results.append(result)
        
        # Cache mentése
        _cache[cache_key] = (results, now)
        
    except httpx.HTTPStatusError as e:
        print(f"Mythical Markets HTTP error: {e}")
    except Exception as e:
        print(f"Mythical Markets error: {e}")
    
    return results
