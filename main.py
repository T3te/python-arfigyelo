# main.py
import asyncio
import re
from typing import List, Dict, Optional
from fastapi import FastAPI, Query, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, Field

from config import (
    APP_TITLE, APP_DESCRIPTION, APP_VERSION, APP_CONTACT,
    CORS_ORIGINS, PRICES_EXAMPLE, PRICES_ENDPOINT_DESCRIPTION
)
from adapters import (
    get_price_from_sarkanyko,
    get_price_from_libertan,
    get_price_from_grandgames,
    get_price_from_novaroll,
    get_price_from_mulligan,
)
from adapters.mythical_adapter import get_price_from_mythical
from adapters.hkk_metadata_adapter import search_card_metadata


def get_hkk_image_url(card_id: int, flags: List[str]) -> str:
    """
    HKK kártya kép URL generálása.
    
    Args:
        card_id: HKK Card ID
        flags: Flag-ek listája (pl. ['FOIL', 'FULL ART'])
    
    Returns:
        HKK kép URL
        - Speciális verziók (FULL ART, GOLDEN): masodlagos=1
        - Sima verzió: alap URL
    """
    base_url = f"https://lapkereso.hkk.hu/HKKCardImage.php?cardID={card_id}"
    
    # Speciális flag-ek keresése (case-insensitive)
    special_flags = ['FULL ART', 'FULL-ART', 'FULLART', 'GOLDEN', 'PROMO', 'EXTENDED ART', 'EXTENDED-ART']
    
    flags_upper = [f.upper().strip() for f in flags]
    has_special = any(flag in flags_upper for flag in special_flags)
    
    if has_special:
        return f"{base_url}&masodlagos=1"
    else:
        return base_url


class CardResult(BaseModel):
    """Egy konkrét kártya egy shopból"""
    shop: str = Field(..., description="Shop neve (pl. 'sarkanyko', 'libertan', 'grandgames')")
    name: str = Field(..., description="Kártya neve tisztítva")
    originalName: str = Field(..., description="Eredeti név flag-ekkel")
    price: int = Field(..., description="Ár forintban")
    currency: str = Field(default="HUF", description="Pénznem")
    productUrl: str = Field(..., description="Direkt link a termékhez")
    imageUrl: Optional[str] = Field(None, description="HKK hivatalos kártya kép URL (lapkereso.hkk.hu)")
    shopImageUrl: Optional[str] = Field(None, description="Webshop saját termék kép URL-je")
    flags: List[str] = Field(default_factory=list, description="Speciális flag-ek (pl. ['FOIL', 'FULL ART'])")
    inStock: bool = Field(True, description="Raktáron van-e")
    # Metadata mezők (opcionális, HKK API-ból)
    cardId: Optional[int] = Field(None, description="HKK kártya ID")
    types: Optional[List[str]] = Field(None, description="Kártya típusok (pl. ['Szörny', 'óriás'])")
    colors: Optional[List[str]] = Field(None, description="Kártya színek (pl. ['Tharr'])")
    rarity: Optional[str] = Field(None, description="Ritkaság (pl. 'Ritka', 'Nem gyakori')")
    text: Optional[str] = Field(None, description="Kártya szabályszövege")
    hkkUrl: Optional[str] = Field(None, description="HKK adatbázis link")


class PriceResponse(BaseModel):
    """API válasz struktúra"""
    cardName: str = Field(..., description="Keresett kártyaév")
    results: List[CardResult] = Field(..., description="Találatok az összes shopból")


class GroupedVariant(BaseModel):
    """Egy variant csoport (pl. FOIL, GOLDEN, Sima)"""
    variant: str = Field(..., description="Variant kategória: Sima, FOIL, FULL-ART, GOLDEN")
    cardName: str = Field(..., description="Kártya név (évszám nélkül, normalizálva)")
    items: List[CardResult] = Field(..., description="Találatok ebben a variant kategóriában")
    minPrice: int = Field(..., description="Legalacsonyabb ár ebben a csoportban (HUF)")
    maxPrice: int = Field(..., description="Legmagasabb ár ebben a csoportban (HUF)")
    shopCount: int = Field(..., description="Hány shop kínálja ezt a variantot")


class GroupedPriceResponse(BaseModel):
    """Csoportosított árak válasz"""
    cardName: str = Field(..., description="Keresett kártyanév")
    groups: List[GroupedVariant] = Field(..., description="Csoportosított találatok variant szerint")
    totalResults: int = Field(..., description="Összes találat száma")
    totalGroups: int = Field(..., description="Csoportok száma")


app = FastAPI(
    title=APP_TITLE,
    description=APP_DESCRIPTION,
    version=APP_VERSION,
    contact=APP_CONTACT,
)

# CORS middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=CORS_ORIGINS,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.get(
    "/api/prices",
    response_model=PriceResponse,
    summary="Kártya árak lekérdezése + metadata",
    description=PRICES_ENDPOINT_DESCRIPTION,
    responses={
        200: {
            "description": "Sikeres lekérdezés, találatok az összes shopból + metadata",
            "content": {"application/json": {"example": PRICES_EXAMPLE}}
        },
        404: {"description": "Nem található ár a megadott névre"}
    }
)
async def get_prices(
    cardName: str = Query(..., min_length=2, description="Kártya neve", examples=["Erdauin Csillaga"]),
    flags: Optional[str] = Query(None, description="HKK API filter flags (pl. 'ujnemzedek')")
):
    # Párhuzamosan futtatjuk mind a 6 shop lekérdezését
    sarkanyko_task = get_price_from_sarkanyko(cardName)
    libertan_task = get_price_from_libertan(cardName)
    grandgames_task = get_price_from_grandgames(cardName)
    novaroll_task = get_price_from_novaroll(cardName)
    mulligan_task = get_price_from_mulligan(cardName)
    mythical_task = get_price_from_mythical(cardName)
    
    sarkanyko_results, libertan_results, grandgames_results, novaroll_results, mulligan_results, mythical_results = await asyncio.gather(
        sarkanyko_task, 
        libertan_task,
        grandgames_task,
        novaroll_task,
        mulligan_task,
        mythical_task,
        return_exceptions=True
    )
    
    # Ha valamelyik exception vagy None, üres lista lesz
    if not isinstance(sarkanyko_results, list):
        sarkanyko_results = []
    if not isinstance(libertan_results, list):
        libertan_results = []
    if not isinstance(grandgames_results, list):
        grandgames_results = []
    if not isinstance(novaroll_results, list):
        novaroll_results = []
    if not isinstance(mulligan_results, list):
        mulligan_results = []
    if not isinstance(mythical_results, list):
        mythical_results = []
    
    # Összegyűjtjük az összes találatot
    all_results = sarkanyko_results + libertan_results + grandgames_results + novaroll_results + mulligan_results + mythical_results

    if not all_results:
        raise HTTPException(status_code=404, detail="Nem található ár a megadott névre.")

    # Felokosítjuk metaadatokkal - pontos név egyezés alapján
    try:
        from utils.common_utils import normalize_name
        
        metadata_results = await search_card_metadata(cardName, flags)
        if metadata_results and len(metadata_results) > 0:
            # Metadata névlista létrehozása (normalizálva) - több kártya is lehet azonos névvel
            metadata_map = {}
            for meta in metadata_results:
                meta_name_normalized = normalize_name(meta.get("name", ""))
                if meta_name_normalized not in metadata_map:
                    metadata_map[meta_name_normalized] = []
                metadata_map[meta_name_normalized].append(meta)
            
            # Minden shop találathoz keresünk pontos metadata párosítást
            for result in all_results:
                # Webshop kép átnevezése shopImageUrl-re
                if "imageUrl" in result and result["imageUrl"]:
                    result["shopImageUrl"] = result["imageUrl"]
                
                # Keresünk pontos név egyezést a metadata-ban
                result_name_normalized = normalize_name(result.get("name", ""))
                
                matched_meta = None
                exact_matches = []
                partial_matches = []
                
                # Pontos és részleges egyezések elkülönítése
                for meta_name_norm, meta_data_list in metadata_map.items():
                    if result_name_normalized == meta_name_norm:
                        # Pontos egyezés
                        exact_matches.extend(meta_data_list)
                    elif result_name_normalized in meta_name_norm or meta_name_norm in result_name_normalized:
                        # Részleges egyezés (pl. "fehér holló" illeszkedik "fehér holló (2025)"-re)
                        partial_matches.extend(meta_data_list)
                
                # Jelöltek kiválasztása flag alapján
                flags = result.get("flags", [])
                has_special_flag = any(flag in ["GOLDEN", "FOIL", "FULL-ART", "FULLART", "FULL ART", "PROMO"] for flag in flags)
                
                if has_special_flag and (exact_matches or partial_matches):
                    # GOLDEN/FOIL kártyák esetén: minden illeszkedő közül a legnagyobb ID
                    all_matches = exact_matches + partial_matches
                    matched_meta = max(all_matches, key=lambda x: x.get("id", 0))
                elif exact_matches:
                    # Normál kártyák esetén: pontos egyezést preferáljuk, DE az ÚJABB KIADÁST (max ID)
                    # Ha több kártya is pontos egyezés (pl. "császári kínmester" 2 verzió), az újabb kerül be
                    matched_meta = max(exact_matches, key=lambda x: x.get("id", 0))
                elif partial_matches:
                    # Ha nincs pontos egyezés, részleges egyezés (legújabb)
                    matched_meta = max(partial_matches, key=lambda x: x.get("id", 0))
                
                # Ha találtunk párosítást, hozzáadjuk a metadata-t
                if matched_meta:
                    card_id = matched_meta.get("id")
                    result["cardId"] = card_id
                    result["types"] = matched_meta.get("types", [])
                    result["colors"] = matched_meta.get("colors", [])
                    result["rarity"] = matched_meta.get("rarity")
                    result["text"] = matched_meta.get("text")
                    result["hkkUrl"] = matched_meta.get("link")
                    
                    # HKK kép URL generálása flag alapján
                    if card_id:
                        result["imageUrl"] = get_hkk_image_url(card_id, result.get("flags", []))
    except Exception as e:
        # Ha metadata lekérdezés hibázik, nem blokkoljuk az árakat
        print(f"Metadata enrichment failed: {e}")

    return {
        "cardName": cardName,
        "results": all_results,
    }


@app.get(
    "/api/grouped-prices",
    response_model=GroupedPriceResponse,
    summary="Csoportosított kártya árak variant szerint",
    description="""
Csoportosítja a kártya árakat név és variant alapján.

**Csoportosítási logika:**
- Név normalizálás **évszám nélkül** (pl. "Fehér holló (2025)" → "fehér holló")
- Variant hierarchia: **GOLDEN > FULL-ART > FOIL > Sima**
- Ha van GOLDEN vagy FULL-ART flag, a FOIL figyelmen kívül marad

**Példa válasz struktúra:**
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
      "variant": "FOIL",
      "cardName": "fehér holló",
      "items": [...],
      "minPrice": 3000,
      "maxPrice": 5000,
      "shopCount": 3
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
  "totalResults": 8,
  "totalGroups": 3
}
```
    """,
    responses={
        200: {"description": "Sikeres lekérdezés, csoportosított találatok"},
        404: {"description": "Nem található ár a megadott névre"},
    },
)
async def get_grouped_prices(
    cardName: str = Query(..., min_length=2, description="Kártya neve", examples=["Fehér holló"]),
    flags: Optional[str] = Query(None, description="HKK API filter flags (pl. 'ujnemzedek')")
):
    """
    Csoportosított árak lekérdezése név és variant alapján.
    """
    from utils.common_utils import normalize_name_without_year, get_variant_from_flags
    
    # Először lekérjük a normál árakat (már metadata-val)
    price_response = await get_prices(cardName)
    all_results = price_response["results"]
    
    if not all_results:
        raise HTTPException(status_code=404, detail="Nem található ár a megadott névre.")
    
    # Csoportosítás: név (ÉVSZÁMMAL, hogy külön kiadások ne keveredjenek) + variant kategória
    # Csak "beholder" prefixet távolítunk el, évszámot NEM
    groups_dict: Dict[tuple, List[CardResult]] = {}
    
    for result in all_results:
        # Név normalizálás: csak lowercase + beholder eltávolítás (évszám marad!)
        card_name = result["name"].lower().strip()
        card_name = re.sub(r"^beholder\s+", "", card_name, flags=re.IGNORECASE).strip()
        
        # Variant kategória meghatározása
        variant = get_variant_from_flags(result.get("flags", []))
        
        # Kulcs: (card_name, variant)
        key = (card_name, variant)
        
        if key not in groups_dict:
            groups_dict[key] = []
        groups_dict[key].append(result)
    
    # Csoportok formázása a response modellhez
    groups = []
    for (card_name, variant), items in groups_dict.items():
        prices = [item["price"] for item in items]
        unique_shops = set(item["shop"] for item in items)
        
        groups.append({
            "variant": variant,
            "cardName": card_name,
            "items": items,
            "minPrice": min(prices),
            "maxPrice": max(prices),
            "shopCount": len(unique_shops),
        })
    
    # Rendezés: GOLDEN > FULL-ART > FOIL > Sima, majd ár szerint
    variant_order = {"GOLDEN": 0, "FULL-ART": 1, "FOIL": 2, "Sima": 3}
    groups.sort(key=lambda g: (variant_order.get(g["variant"], 99), g["minPrice"]))
    
    return {
        "cardName": cardName,
        "groups": groups,
        "totalResults": len(all_results),
        "totalGroups": len(groups),
    }
