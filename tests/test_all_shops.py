# test_all_shops.py - Mind a 4 shop tesztelése
import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import asyncio
from adapters import get_price_from_sarkanyko, get_price_from_libertan, get_price_from_grandgames, get_price_from_novaroll

async def test_all_shops(card_name: str):
    print(f"\n{'='*70}")
    print(f"Keresés: '{card_name}'")
    print(f"{'='*70}\n")
    
    # Párhuzamosan futtatjuk mind a 4 shopot
    sarkanyko_task = get_price_from_sarkanyko(card_name)
    libertan_task = get_price_from_libertan(card_name)
    grandgames_task = get_price_from_grandgames(card_name)
    novaroll_task = get_price_from_novaroll(card_name)
    
    sarkanyko_results, libertan_results, grandgames_results, novaroll_results = await asyncio.gather(
        sarkanyko_task, 
        libertan_task,
        grandgames_task,
        novaroll_task,
        return_exceptions=True
    )
    
    # Shop eredmények
    shops_data = [
        ("Sárkánykő", sarkanyko_results),
        ("Libertan", libertan_results),
        ("GrandGames", grandgames_results),
        ("NovaRoll TCG", novaroll_results),
    ]
    
    for shop_name, results in shops_data:
        if isinstance(results, Exception):
            print(f"❌ {shop_name}: {results}")
            continue
        
        print(f"🏪 {shop_name}: {len(results)} találat")
        for r in results:
            flags = f" [{', '.join(r['flags'])}]" if r['flags'] else ""
            stock = "✓" if r.get('inStock', True) else "✗"
            print(f"   {stock} {r['name']}{flags}: {r['price']:,} Ft")
        print()
    
    # Összesítés
    all_results = []
    for _, results in shops_data:
        if not isinstance(results, Exception):
            all_results.extend(results)
    
    print(f"📊 Összesen: {len(all_results)} találat mind a 3 shopból\n")
    
    # Legolcsóbb
    if all_results:
        cheapest = min(all_results, key=lambda x: x['price'])
        print(f"💰 Legolcsóbb: {cheapest['shop'].upper()} - {cheapest['name']} = {cheapest['price']:,} Ft")

async def main():
    await test_all_shops("A behemótok üvöltése")
    await test_all_shops("Császári kínmester")

asyncio.run(main())
