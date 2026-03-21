import asyncio
import httpx
import time
import sys

FACADE_URL = "http://localhost:8000/transaction"
STATS_URL = "http://localhost:8000/stats"
GET_BALANCE_URL = "http://localhost:8000/user"
ACCOUNTS_URL = "http://localhost:8000/accounts"

REQUESTS_PER_USER = 50 
CLIENTS_COUNT = 10

async def send_requests(user_id, count):
    async with httpx.AsyncClient(timeout=60.0) as client:
        for i in range(count):
            try:
                resp = await client.post(FACADE_URL, json={"user_id": user_id, "amount": 1})
                if resp.status_code != 200:
                    print(f"Server error for {user_id}: {resp.status_code} - {resp.text}")
            except Exception as e:
                print(f"Network error for {user_id}: {repr(e)}")

            await asyncio.sleep(0.02)

async def run_scenario_1():
    print(f"\nSCENARIO 1: {CLIENTS_COUNT} clients, everyone writes to THEIR OWN account")
    tasks = []
    for i in range(CLIENTS_COUNT):
        tasks.append(send_requests(f"user_{i}", REQUESTS_PER_USER))

    start_time = time.time()
    await asyncio.gather(*tasks)
    total_time = time.time() - start_time

    print("Checking final balances...")
    async with httpx.AsyncClient() as client:
        try:
            resp = await client.get(ACCOUNTS_URL)
            data = resp.json()
            balances = data.get('balances', {})

            expected = REQUESTS_PER_USER
            all_correct = True

            for i in range(CLIENTS_COUNT):
                user_id = f"user_{i}"
                balance = balances.get(user_id, 0)
                print(f"{user_id}: {balance} (expected: {expected})")

                if balance != expected:
                    all_correct = False
                    lost = expected - balance
                    print(f"ERROR: Lost {lost} transactions!")

            if all_correct:
                print("\nAll balances are correct!")
            else:
                print("\nRACE CONDITION: Some balances are incorrect!")

        except Exception as e:
            print(f"Error checking balances: {e}")

    return total_time

async def run_scenario_2():
    target_user = "shared_account"
    print(f"\nSCENARIO 2: {CLIENTS_COUNT} clients, all write to ONE account '{target_user}'")

    tasks = []
    for _ in range(CLIENTS_COUNT):
        tasks.append(send_requests(target_user, REQUESTS_PER_USER))

    start_time = time.time()
    await asyncio.gather(*tasks)
    total_time = time.time() - start_time

    print("Checking final balance...")
    async with httpx.AsyncClient() as client:
        try:
            resp = await client.get(f"{GET_BALANCE_URL}/{target_user}")
            data = resp.json()

            final_bal = data.get('balance')
            expected = CLIENTS_COUNT * REQUESTS_PER_USER
            if final_bal is None:
                print("SERVER ERROR: Server did not return a balance.")
                return total_time

            print(f"Final balance: {final_bal}")
            print(f"Expected: {expected}")

            if final_bal != expected:
                lost = expected - final_bal
                print(f"RACE CONDITION: Lost {lost} transactions ({(lost/expected)*100:.2f}%)")
            else:
                print("No data loss! Atomic DB operations work perfectly.")
        except Exception as e:
            print(f"Error checking balance: {e}")

    return total_time

async def main():
    if len(sys.argv) < 2:
        print("Usage:")
        print("python test_perf_async.py 1 -> Run Scenario 1 (Different users)")
        print("python test_perf_async.py 2 -> Run Scenario 2 (Shared account)")
        return

    mode = sys.argv[1]

    if mode == "1":
        total_time = await run_scenario_1()
    elif mode == "2":
        total_time = await run_scenario_2()
    else:
        print("Unknown mode. Use 1 or 2.")
        return

    total_requests = CLIENTS_COUNT * REQUESTS_PER_USER
    print(f"\n=== TEST FINISHED ===")
    print(f"Total requests: {total_requests}")
    print(f"Total time: {total_time:.2f} seconds")
    print(f"Throughput: {total_requests / total_time:.2f} req/sec")

    try:
        async with httpx.AsyncClient() as client:
            stats = await client.get(STATS_URL)
            print("\nINTERNAL LATENCY STATS")
            print(stats.json())
    except:
        print("Could not get stats from Facade")

if __name__ == "__main__":
    asyncio.run(main())