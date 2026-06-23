# adapters/novaroll_adapter.py
import re
import httpx
from typing import List, Dict
from urllib.parse import quote_plus
from utils.common_utils import extract_flags, normalize_name
from utils.cache_utils import get_cached, set_cached

BASE_URL = "https://novarolltcg.hu"
TIMEOUT = 10.0


async def get_price_from_novaroll(card_name: str) -> List[Dict]:
    """
    NovaRoll TCG WordPress/WooCommerce webshop lekérdezése.
    
    Stratégia:
    1. Keresési oldal lekérése (?s=KERESÉS)
    2. Termék linkek kiszedése a találati oldalról
    3. Minden termék oldalának PÁRHUZAMOS scrape-elése az árért
    
    Cache-eli az eredményeket 5 percre.
    """
    # Cache kulcs
    cache_key = f"novaroll:{normalize_name(card_name)}"
    cached_result = get_cached(cache_key, ttl=300)
    if cached_result is not None:
        return cached_result
    
    # Connection pooling optimalizálás (több párhuzamos kapcsolat)
    limits = httpx.Limits(max_keepalive_connections=10, max_connections=20)
    async with httpx.AsyncClient(timeout=TIMEOUT, limits=limits) as client:
        # 1. Keresési oldal lekérése
        search_url = f"{BASE_URL}/?s={quote_plus(card_name)}"
        
        try:
            response = await client.get(search_url)
            response.raise_for_status()
        except Exception as e:
            print(f"NovaRoll search error: {e}")
            return []
        
        html = response.text
        
        # 2. Termék linkek kiszedése
        # Mintapélda: <a href="https://novarolltcg.hu/termek/az-agy-kifacsarasa-2025-foil/">
        product_links = re.findall(
            r'<a\s+href="(https://novarolltcg\.hu/termek/[^"]+)"',
            html
        )
        
        # Deduplikálás (linkek többször is szerepelhetnek)
        product_links = list(set(product_links))
        
        if not product_links:
            return []
        
        # 3. Termék oldalak PÁRHUZAMOS scrape-elése (asyncio.gather)
        # Max 10 termék, de párhuzamosan letöltve = sokkal gyorsabb
        import asyncio
        
        product_links_limited = product_links[:10]
        
        scrape_tasks = [
            scrape_product_page(client, url, card_name)
            for url in product_links_limited
        ]
        
        # Párhuzamosan futtatjuk az összes termék oldal letöltését
        scraped_results = await asyncio.gather(*scrape_tasks, return_exceptions=True)
        
        # Csak a sikeres eredményeket tartjuk meg
        results = [
            result for result in scraped_results
            if result and not isinstance(result, Exception)
        ]
        
        # Cache-eljük az eredményt
        set_cached(cache_key, results)
        
        return results


async def scrape_product_page(client: httpx.AsyncClient, url: str, search_term: str) -> Dict:
    """
    Egy termék oldal scrape-elése.
    
    Kigyűjti:
    - Név (h1 címből)
    - Ár (price meta tag vagy HTML-ből)
    - Raktár státusz (kosárba gomb vagy "Elfogyott" szöveg)
    - Kép URL
    """
    try:
        response = await client.get(url)
        response.raise_for_status()
    except Exception as e:
        print(f"NovaRoll product page error: {e}")
        return None
    
    html = response.text
    
    # Név kinyerése - <h1> tag vagy title
    name_match = re.search(r'<h1[^>]*>([^<]+)</h1>', html)
    if not name_match:
        return None
    
    product_name = name_match.group(1).strip()
    
    # Flag-ek és tiszta név
    clean_name, flags = extract_flags(product_name)
    normalized_search = normalize_name(search_term)
    normalized_product = normalize_name(clean_name)
    
    # Ellenőrzés: releváns-e a találat
    if normalized_search not in normalized_product:
        return None
    
    # Ár kinyerése
    # WooCommerce HTML: <span class="woocommerce-Price-amount"><bdi>2 000,00&nbsp;<span>&#70;&#116;</span></bdi></span>
    # Az "Ft" HTML entity-ként: &#70;&#116; vagy &nbsp; és egyéb entitások is lehetnek
    # Regex: keresünk "<bdi>SZÁMOK,NN" mintát a woocommerce-Price-amount class után
    price_match = re.search(
        r'<span[^>]*class="[^"]*woocommerce-Price-amount[^"]*"[^>]*>.*?<bdi>([\d\s]+),(\d{2})',
        html,
        re.IGNORECASE | re.DOTALL
    )
    
    if not price_match:
        # Fallback: egyszerűbb minta numbers,decimals bármi előtt  Ft vagy &#70;&#116;
        price_match = re.search(r'([\d\s]+),(\d{2})\s*(?:&nbsp;)?(?:<span[^>]*>)?(?:&#70;&#116;|Ft)', html, re.IGNORECASE)
    
    if not price_match:
        return None
    
    # "2 000" + "00" -> "2000.00"
    price_str = price_match.group(1).replace(' ', '').replace('\u00a0', '') + '.' + price_match.group(2)
    
    try:
        price = int(float(price_str))
    except ValueError:
        return None
    
    # Raktár státusz
    # "Elfogyott" vagy kosárba gomb
    stock = True
    if re.search(r'Elfogyott|Nincs raktáron|Out of stock', html, re.IGNORECASE):
        stock = False
    
    # Kép URL - og:image meta tag
    image_url = None
    image_match = re.search(r'<meta\s+property="og:image"\s+content="([^"]+)"', html)
    if image_match:
        image_url = image_match.group(1)
    
    return {
        "shop": "NovaRoll TCG",
        "name": product_name,
        "originalName": product_name,
        "price": price,
        "currency": "HUF",
        "productUrl": url,
        "imageUrl": image_url,
        "flags": flags,
        "inStock": stock,
    }


async def pick_all_matches(results: List[Dict], card_name: str) -> List[Dict]:
    """
    Már a scrape_product_page szűr, de ha kell extra logika.
    """
    return results
