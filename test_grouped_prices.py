"""
Teszt: /api/grouped-prices endpoint - csoportosított árak
"""
from fastapi.testclient import TestClient
from main import app
import json

client = TestClient(app)

print("🔍 Tesztelés: /api/grouped-prices endpoint\n")
print("=" * 80)

# Teszt: Fehér holló keresés
response = client.get('/api/grouped-prices?cardName=Fehér holló')
data = response.json()

print(f"\n📋 Keresés: {data['cardName']}")
print(f"📊 Összesen: {data['totalResults']} találat, {data['totalGroups']} csoport\n")

for group in data['groups']:
    variant = group['variant']
    card_name = group['cardName']
    min_price = group['minPrice']
    max_price = group['maxPrice']
    shop_count = group['shopCount']
    item_count = len(group['items'])
    
    print(f"🏷️  {variant}")
    print(f"   Név: {card_name}")
    print(f"   Ár: {min_price} - {max_price} Ft")
    print(f"   Shopok: {shop_count} db")
    print(f"   Találatok: {item_count} db")
    print(f"   Shopok listája: {', '.join(set(item['shop'] for item in group['items']))}")
    print()

print("=" * 80)
print("\n✅ Teszt befejezve! Ellenőrizd:")
print("  • A GOLDEN és FULL-ART csoportban nincs-e FOIL-only találat")
print("  • Az évszámok (2025) el vannak-e távolítva a cardName-ből")
print("  • A csoportok sorrendje helyes-e (GOLDEN > FULL-ART > FOIL > Sima)")
