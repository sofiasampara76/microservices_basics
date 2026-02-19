import asyncio
import httpx
import time
import sys

FACADE_URL = "http://127.0.0.1:8000/transaction"
STATS_URL = "http://127.0.0.1:8000/stats"
GET_BALANCE_URL = "http://127.0.0.1:8000/user"

# Налаштування тесту
REQUESTS_PER_USER = 2000
CLIENTS_COUNT = 10

async def send_requests(user_id, count):
    async with httpx.AsyncClient() as client:
        for _ in range(count):
            try:
                # amount=1
                await client.post(FACADE_URL, json={"user_id": user_id, "amount": 1}, timeout=30.0)
            except Exception as e:
                print(f"Error for {user_id}: {e}")

async def run_scenario_1():
    print(f"\n--- SCENARIO 1: {CLIENTS_COUNT} клієнтів, кожен пише на СВІЙ рахунок ---")
    tasks = []
    for i in range(CLIENTS_COUNT):
        tasks.append(send_requests(f"user_{i}", REQUESTS_PER_USER))
    
    start_time = time.time()
    await asyncio.gather(*tasks)
    total_time = time.time() - start_time
    
    return total_time

async def run_scenario_2():
    target_user = "shared_account"
    print(f"\n--- SCENARIO 2: {CLIENTS_COUNT} клієнтів, всі пишуть на ОДИН рахунок '{target_user}' ---")
    
    # --- ВИПРАВЛЕННЯ: Додано відправку запитів ---
    tasks = []
    for i in range(CLIENTS_COUNT):
        tasks.append(send_requests(target_user, REQUESTS_PER_USER))
    
    start_time = time.time()
    await asyncio.gather(*tasks)
    total_time = time.time() - start_time
    # ---------------------------------------------

    print("Checking final balance...")
    async with httpx.AsyncClient() as client:
        try:
            resp = await client.get(f"{GET_BALANCE_URL}/{target_user}")
            data = resp.json()
            
            final_bal = data.get('balance')
            # Використовуємо глобальну змінну REQUESTS_PER_USER
            expected = CLIENTS_COUNT * REQUESTS_PER_USER
            
            if final_bal is None:
                print(f"❌ SERVER ERROR: Server did not return a balance.")
                print(f"Server response: {data}")
                return total_time
            
            print(f"Final balance: {final_bal}")
            print(f"Expected:      {expected}")
            
            if final_bal != expected:
                lost = expected - final_bal
                print(f"⚠️  RACE CONDITION DETECTED: Lost {lost} transactions ({(lost/expected)*100:.2f}%)")
            else:
                print("✅ No data loss.")
        except Exception as e:
            print(f"Error checking balance: {e}")

    return total_time

async def main():
    if len(sys.argv) < 2:
        print("Використання:")
        print("  python test_performance.py 1  -> Запустити Сценарій 1 (Різні юзери)")
        print("  python test_performance.py 2  -> Запустити Сценарій 2 (Спільний рахунок)")
        return

    mode = sys.argv[1]
    
    if mode == "1":
        total_time = await run_scenario_1()
    elif mode == "2":
        total_time = await run_scenario_2()
    else:
        print("Невідомий режим. Використовуй 1 або 2.")
        return

    total_requests = CLIENTS_COUNT * REQUESTS_PER_USER
    print(f"\n--- TEST FINISHED ---")
    print(f"Total requests: {total_requests}")
    print(f"Total time: {total_time:.2f} seconds")
    print(f"RPS (Throughput): {total_requests / total_time:.2f} req/sec")

    try:
        async with httpx.AsyncClient() as client:
            stats = await client.get(STATS_URL)
            print("\n--- INTERNAL LATENCY STATS (Average) ---")
            print(stats.json())
    except:
        print("Could not get stats from Facade")

if __name__ == "__main__":
    asyncio.run(main())