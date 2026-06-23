# sarkanyko_adapter.py
import re
import time
from typing import Optional, List, Dict
import httpx
from utils.common_utils import extract_flags, normalize_name
from utils.cache_utils import get_cached, set_cached

BASE_URL = "https://hkk.sarkanyko.hu"

SEARCH_URL_TEMPLATE = (
    BASE_URL
    + "/ajax_service.php"
    + "?module=search&service=search&action=searchAutocomplete"
    + "&__token={token}&q={query}&limit=10&timestamp={ts}"
)

# Cache a token
_token_cache: Optional[str] = None
_token_timestamp: float = 0
TOKEN_CACHE_DURATION = 3600  # 1 óra


async def get_fresh_token(client: httpx.AsyncClient) -> Optional[str]:
    """
    Lekéri a friss tokent a kezdőoldalról.
    Ugyanazt a client-et használja, hogy megőrizze a session cookie-kat.
    """
    try:
        resp = await client.get(BASE_URL)
        resp.raise_for_status()
        html = resp.text
        
        # Keresés a __token paraméterére a HTML-ben
        # Például: __token=abc123 vagy "__token":"abc123"
        match = re.search(r'__token["\s]*[:=]["\s]*([a-f0-9]{32})', html, re.IGNORECASE)
        if match:
            return match.group(1)
            
    except Exception as e:
        print(f"Token fetch error: {e}")
    
    return None


def parse_autocomplete_response(text: str) -> List[Dict]:
    """
    Bemenet: teljes raw szöveg P|... P|... formátumban.
    Kimenet: rekordok listája dict-ben.
    """
    text = text.strip()
    if not text:
        return []

    # Előbb távolítsuk el a HTML tageket az árból
    text = re.sub(r'<b>(.*?)</b>', r'\1', text)
    
    # P| vagy \nP| splittel
    chunks = re.split(r'\s*P\|', text)
    records = []

    for chunk in chunks:
        chunk = chunk.strip()
        if not chunk:
            continue
            
        parts = chunk.split("|")
        if len(parts) < 5:
            continue

        id_str, name, price_text, img_path, url = parts[:5]

        # 1 000 Ft -> 1000
        digits = re.sub(r"\D", "", price_text)
        price = int(digits) if digits else None
        
        # Flag-ek felismerése
        clean_name, flags = extract_flags(name.strip())

        records.append(
            {
                "id": int(id_str),
                "name": clean_name,
                "originalName": name.strip(),
                "flags": flags,
                "priceText": price_text.strip(),
                "price": price,
                "currency": "HUF",
                "imageUrl": f"{BASE_URL}/{img_path}",
                "productUrl": url,
            }
        )

    return records


def pick_all_matches(records: List[Dict], card_name: str) -> List[Dict]:
    """Visszaadja az összes matching találatot (különböző változatokat is)."""
    if not records:
        return []

    target = normalize_name(card_name)
    matches = []

    # 1) exact match név alapján - minden változat
    for rec in records:
        if normalize_name(rec["name"]) == target:
            matches.append(rec)
    
    if matches:
        return matches

    # 2) részleges match (target benne van a névben)
    for rec in records:
        if target in normalize_name(rec["name"]):
            matches.append(rec)
    
    if matches:
        return matches

    # 3) fallback: első találat
    return [records[0]] if records else []


async def get_price_from_sarkanyko(card_name: str) -> Optional[Dict]:
    """
    Meghívja az ajax keresőt, feldolgozza a választ, visszaadja a legjobb match-et.
    Cache-eli az eredményeket 5 percre.
    """
    # Cache kulcs: shop név + kártya név (normalizált)
    cache_key = f"sarkanyko:{normalize_name(card_name)}"
    
    # Próbáljuk meg cache-ből
    cached_result = get_cached(cache_key, ttl=300)  # 5 perc cache
    if cached_result is not None:
        return cached_result
    
    timeout = httpx.Timeout(10.0, connect=10.0)
    async with httpx.AsyncClient(timeout=timeout, follow_redirects=True) as client:
        # Először lekérjük a tokent (és ezzel a session cookie-kat is)
        token = await get_fresh_token(client)
        if not token:
            return []
        
        query = card_name
        ts = str(int(time.time() * 1000))

        url = SEARCH_URL_TEMPLATE.format(
            token=token,
            query=httpx.QueryParams({"q": query})["q"],
            ts=ts,
        )

        # Ugyanazzal a client-tel hívjuk meg az ajax endpointot
        resp = await client.get(url)
        resp.raise_for_status()
        text = resp.text

    records = parse_autocomplete_response(text)
    matches = pick_all_matches(records, card_name)

    if not matches:
        return []

    # Egységesített output forma minden találathoz
    results = []
    for match in matches:
        if match["price"] is not None:
            results.append({
                "shop": "sarkanyko",
                "name": match["name"],
                "originalName": match["originalName"],
                "flags": match["flags"],
                "price": match["price"],
                "currency": "HUF",
                "productUrl": match["productUrl"],
                "imageUrl": match.get("imageUrl"),
                "inStock": True,
            })
    
    # Cache-eljük az eredményt
    set_cached(cache_key, results)
    
    return results
