# common_utils.py - Közös segédfüggvények
import re
from typing import List

# Speciális flag-ek amiket kezelünk
SPECIAL_FLAGS = [
    "foil",
    "full art",
    "golden",
    "promo",
    "extended art",
    "Full-art",
    "FULL ART",
    "FOIL",
]


def normalize_name_without_year(name: str) -> str:
    """
    Kártyanév normalizálása évszám nélkül csoportosításhoz.
    Eltávolítja: évszámokat, extra szóközöket.
    Kisbetűsít.
    
    Példa: "Fehér holló (2025)" -> "fehér holló"
    """
    # Évszám eltávolítása (pl. "(2025)", "(2024)")
    name = re.sub(r'\s*\(\d{4}\)\s*', ' ', name)
    # Kisbetűsít + több szóköz -> egy szóköz
    name = ' '.join(name.lower().split())
    return name.strip()


def get_variant_from_flags(flags: List[str]) -> str:
    """
    Flag hierarchia alapján meghatározza a variant típust.
    
    Hierarchia: GOLDEN > FULL-ART > FOIL > Sima
    
    Ha van GOLDEN vagy FULL-ART flag, a FOIL figyelmen kívül marad.
    """
    if not flags:
        return "Sima"
    
    flags_upper = [f.upper().strip() for f in flags]
    
    # GOLDEN ellenőrzés
    if "GOLDEN" in flags_upper:
        return "GOLDEN"
    
    # FULL-ART ellenőrzés (különböző formák)
    full_art_variants = ["FULL-ART", "FULLART", "FULL ART"]
    if any(variant in flags_upper for variant in full_art_variants):
        return "FULL-ART"
    
    # FOIL ellenőrzés (csak ha nincs magasabb prioritású flag)
    if "FOIL" in flags_upper:
        return "FOIL"
    
    return "Sima"


def extract_flags(name: str) -> tuple[str, List[str]]:
    """
    Kiszedi a speciális flag-eket a névből.
    Visszaadja: (tisztított_név, flag_lista)
    """
    flags = []
    clean_name = name
    
    for flag in SPECIAL_FLAGS:
        # Case-insensitive keresés
        pattern = re.compile(re.escape(flag), re.IGNORECASE)
        if pattern.search(clean_name):
            flags.append(flag.upper())
            # Eltávolítjuk a flag-et a névből
            clean_name = pattern.sub("", clean_name)
    
    # Tisztítás: extra szóközök, zárójelek üresek, stb.
    clean_name = re.sub(r"\s+", " ", clean_name)
    clean_name = re.sub(r"\(\s*\)", "", clean_name)
    clean_name = clean_name.strip()
    
    return clean_name, flags


def normalize_name(name: str) -> str:
    """Egyszerű név-normalizálás (kisbetű, szóköz, trim)."""
    # Először kiszedi a flag-eket
    clean_name, _ = extract_flags(name)
    return re.sub(r"\s+", " ", clean_name).strip().lower()


def normalize_name_without_year(name: str) -> str:
    """
    Név normalizálás évszám nélkül csoportosításhoz.
    Eltávolítja az évszámokat mint (2025), (2024) stb.
    Eltávolítja a "beholder" előtagot is.
    """
    # Először normalizáljuk
    normalized = normalize_name(name)
    # Eltávolítjuk az évszámokat: (2023), (2024), (2025) stb.
    normalized = re.sub(r"\s*\(\d{4}\)\s*", " ", normalized)
    # Eltávolítjuk a "beholder" előtagot (case-insensitive)
    normalized = re.sub(r"^beholder\s+", "", normalized, flags=re.IGNORECASE)
    # Extra szóközök tisztítása
    normalized = re.sub(r"\s+", " ", normalized).strip()
    return normalized


def get_variant_category(flags: List[str]) -> str:
    """
    Meghatározza a kártya variant kategóriáját flag alapján.
    Hierarchia: GOLDEN > FULL-ART > FOIL > Sima
    
    Ha van GOLDEN vagy FULL-ART, a FOIL figyelmen kívül marad.
    """
    if not flags:
        return "Sima"
    
    # Flag normalizálás (upper case)
    flags_upper = [f.upper().replace("-", " ").replace("  ", " ") for f in flags]
    
    # GOLDEN kategória
    if "GOLDEN" in flags_upper:
        return "GOLDEN"
    
    # FULL-ART kategória (különböző változatok)
    full_art_variants = ["FULL ART", "FULLART", "FULL-ART"]
    if any(variant in " ".join(flags_upper) for variant in full_art_variants):
        return "FULL-ART"
    
    # FOIL kategória (csak ha nincs GOLDEN vagy FULL-ART)
    if "FOIL" in flags_upper:
        return "FOIL"
    
    # Alapértelmezett
    return "Sima"
