# test_flags.py - Flag felismerés tesztelése
import sys
sys.path.insert(0, '..')
import asyncio
from adapters import get_price_from_sarkanyko
from utils import extract_flags

# Teszt flag extraction
test_names = [
    "A behemótok üvöltése",
    "A behemótok üvöltése (foil)",
    "Császári kínmester",
    "Császári kínmester foil",
    "Black Lotus FULL ART",
    "Lightning Bolt (Golden)",
]

print("=== Flag Extraction Test ===")
for name in test_names:
    clean, flags = extract_flags(name)
    print(f"{name:40} -> {clean:30} flags: {flags}")

print("\n=== Live API Test ===")
async def test_live():
    test_cards = ["A behemótok üvöltése", "Császári kínmester"]
    for card in test_cards:
        result = await get_price_from_sarkanyko(card)
        print(f"\n{card}:")
        if result:
            print(f"  Name: {result['name']}")
            print(f"  Original: {result['originalName']}")
            print(f"  Flags: {result['flags']}")
            print(f"  Price: {result['price']} {result['currency']}")
        else:
            print(f"  No result found")

asyncio.run(test_live())
