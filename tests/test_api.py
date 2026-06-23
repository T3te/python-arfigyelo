# test_api.py - API tesztek különböző kártyákkal
import asyncio
import httpx

BASE_URL = "http://127.0.0.1:8000"

test_cards = [
    "Császári kínmester",
    "Császári gálya",
    "teknős",
    "Black Lotus",  # valószínűleg nem lesz találat
    "gálya",
    "A behemótok üvöltése",
    "A behemótok üvöltése foil",  # foil változat keresése
]

async def test_card(card_name: str):
    async with httpx.AsyncClient() as client:
        try:
            resp = await client.get(
                f"{BASE_URL}/api/prices",
                params={"cardName": card_name},
                timeout=15.0
            )
            print(f"\n✓ {card_name}: {resp.status_code}")
            if resp.status_code == 200:
                data = resp.json()
                results = data.get("results", [])
                print(f"  Találatok: {len(results)} db")
                for result in results:
                    flags_str = f" [{', '.join(result.get('flags', []))}]" if result.get('flags') else ""
                    print(f"  - {result['shop']}: {result['name']}{flags_str} = {result['price']} {result['currency']}")
                    print(f"    Original: {result.get('originalName', result['name'])}")
                    print(f"    URL: {result['productUrl']}")
            else:
                print(f"  Error: {resp.text}")
        except Exception as e:
            print(f"\n✗ {card_name}: {e}")

async def main():
    print("=== API Tesztek ===")
    for card in test_cards:
        await test_card(card)

if __name__ == "__main__":
    asyncio.run(main())
