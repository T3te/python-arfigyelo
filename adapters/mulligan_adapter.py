import httpx
import re
from typing import List, Tuple, Optional
from utils.common_utils import extract_flags, normalize_name
from utils.cache_utils import get_cached, set_cached

# Base URL for Mulligan
BASE_URL = "https://www.mulligan.hu"

# Cache for timestamp and hash (valid for page session)
_cached_params: Optional[Tuple[str, str]] = None  # (timestamp, hash)


async def get_search_params(client: httpx.AsyncClient) -> Tuple[str, str]:
    """
    Extract timestamp (s) and hash (u) parameters from the main page.
    These are embedded in the search input's onKeyUp attribute.
    Returns: (timestamp, hash)
    """
    global _cached_params
    
    # Return cached params if available
    if _cached_params:
        return _cached_params
    
    try:
        response = await client.get(BASE_URL)
        response.raise_for_status()
        html = response.text
        
        # Search for ProductInstantSearch function call in HTML
        # Pattern: ProductInstantSearch(this, 'hu', 'productsinstantsearchbox', '20251212000457', '718eec2462e0c3918a59f9af4dafffa8')
        pattern = r"ProductInstantSearch\(this,\s*'hu',\s*'productsinstantsearchbox',\s*'([^']+)',\s*'([^']+)'\)"
        match = re.search(pattern, html)
        
        if match:
            timestamp = match.group(1)
            hash_value = match.group(2)
            _cached_params = (timestamp, hash_value)
            return timestamp, hash_value
        else:
            raise Exception("Could not find search parameters in Mulligan main page")
    
    except Exception as e:
        print(f"Error fetching Mulligan search params: {e}")
        raise


async def search_card(card_name: str) -> List[dict]:
    """
    Search for a card on Mulligan.hu using their instant search API.
    Returns list of results with name, price, url, flags, stock.
    """
    # Check cache first
    cache_key = f"mulligan:{normalize_name(card_name)}"
    cached_result = get_cached(cache_key)
    if cached_result is not None:
        return cached_result
    
    results = []
    
    async with httpx.AsyncClient(timeout=30.0, follow_redirects=True) as client:
        try:
            # Get fresh timestamp and hash from main page
            timestamp, hash_value = await get_search_params(client)
            
            # Make the instant search request
            search_url = f"{BASE_URL}/productsinstantsearch.php"
            params = {
                "l": "hu",
                "k": card_name,
                "s": timestamp,
                "u": hash_value
            }
            
            response = await client.get(search_url, params=params)
            response.raise_for_status()
            html = response.text
            
            if not html.strip():
                # Empty response means no results
                set_cached(cache_key, results)
                return results
            
            # Parse HTML response
            # Structure: <li class="itembox"><a href="termek/{slug}"><img alt="{name}" /></a>
            #            Price: Ára: <span class="price"><nobr>XXX Ft</nobr></span>
            
            # Extract all product items
            items = re.findall(r'<li\s+class="itembox">(.*?)</li>', html, re.DOTALL | re.IGNORECASE)
            
            for item in items:
                # Extract product URL
                url_match = re.search(r'<a\s+href="(termek/[^"]+)"', item)
                if not url_match:
                    continue
                product_url = BASE_URL + "/" + url_match.group(1)
                
                # Extract product name from img alt or span.prodname
                # Try img alt first
                name_match = re.search(r'<img[^>]*alt="([^"]+)"', item)
                if not name_match:
                    # Try prodname span (may contain HTML like <br>)
                    name_match = re.search(r'<span[^>]*class="prodname"[^>]*>(.*?)<span', item, re.DOTALL)
                if not name_match:
                    continue
                raw_name = name_match.group(1).strip()
                # Remove HTML tags like <br>
                raw_name = re.sub(r'<[^>]+>', ' ', raw_name).strip()
                
                # Extract and clean flags from name
                clean_name, flags = extract_flags(raw_name)
                
                # Extract price
                price_match = re.search(r'Ára:\s*<span[^>]*class="price"[^>]*>\s*<nobr>([\d\s]+)\s*Ft</nobr>', item, re.DOTALL)
                if not price_match:
                    continue
                
                price_str = price_match.group(1).replace(" ", "").strip()
                try:
                    price = int(price_str)
                except ValueError:
                    continue
                
                # Check stock status
                in_stock = True
                if "elfogyott" in item.lower() or "nincs raktáron" in item.lower():
                    in_stock = False
                
                # Biztonsági szűrés: csak akkor add hozzá, ha a keresett kifejezés szerepel a névben
                # Normalizált összehasonlítás (kisbetű, ékezetek megtartva)
                search_term_normalized = normalize_name(card_name)
                name_normalized = normalize_name(clean_name)
                
                if search_term_normalized in name_normalized:
                    results.append({
                        "shop": "mulligan",
                        "name": clean_name,
                        "originalName": raw_name,
                        "price": price,
                        "currency": "HUF",
                        "productUrl": product_url,
                        "imageUrl": None,  # Can be extracted if needed
                        "flags": flags,
                        "inStock": in_stock
                    })
        
        except Exception as e:
            print(f"Error searching Mulligan: {e}")
    
    # Cache the results
    set_cached(cache_key, results)
    return results
