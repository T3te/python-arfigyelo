# tests/test_performance.py
import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import asyncio
import time
from adapters import get_price_from_sarkanyko, get_price_from_libertan, get_price_from_grandgames, get_price_from_novaroll
from utils.cache_utils import clear_cache, get_cache_stats


async def benchmark_query(card_name: str, label: str):
    """Benchmark egy lekérdezés idejét."""
    print(f"\n{'='*60}")
    print(f"{label}: '{card_name}'")
    print(f"{'='*60}")
    
    start = time.time()
    
    results = await asyncio.gather(
        get_price_from_sarkanyko(card_name),
        get_price_from_libertan(card_name),
        get_price_from_grandgames(card_name),
        get_price_from_novaroll(card_name),
        return_exceptions=True
    )
    
    elapsed = time.time() - start
    
    total_results = sum(len(r) if isinstance(r, list) else 0 for r in results)
    
    print(f"⏱️  Idő: {elapsed:.2f}s")
    print(f"📊 Találatok: {total_results}")
    
    return elapsed


async def main():
    print("🚀 PERFORMANCE BENCHMARK")
    print("="*60)
    
    card_name = "A behemótok üvöltése"
    
    # 1. Első futás - cache üres
    clear_cache()
    time1 = await benchmark_query(card_name, "1. futás (NINCS cache)")
    
    stats = get_cache_stats()
    print(f"\n📦 Cache státusz: {stats['entries']} bejegyzés")
    
    # 2. Második futás - cache-ből
    time2 = await benchmark_query(card_name, "2. futás (VAN cache)")
    
    # 3. Harmadik futás - cache-ből
    time3 = await benchmark_query(card_name, "3. futás (VAN cache)")
    
    print(f"\n{'='*60}")
    print(f"📈 ÖSSZEGZÉS")
    print(f"{'='*60}")
    print(f"Első futás (nincs cache):  {time1:.2f}s")
    print(f"Második futás (van cache): {time2:.2f}s  -> {((time1-time2)/time1*100):.0f}% gyorsabb")
    print(f"Harmadik futás (van cache):{time3:.2f}s  -> {((time1-time3)/time1*100):.0f}% gyorsabb")
    print(f"\n💡 Cache ~{time2:.3f}s helyett ~{time1:.3f}s = {time1/time2:.1f}x gyorsítás!")


if __name__ == "__main__":
    asyncio.run(main())
