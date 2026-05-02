import asyncio
import time
import aiohttp

BASE_URL = "http://127.0.0.1:64803"
TRANSACTIONS_PER_CLIENT = 10000
NUM_CLIENTS = 10

async def make_requests(session, user_id, count):
    """Функція, яка відправляє POST запити для конкретного користувача"""
    url = f"{BASE_URL}/transaction"
    payload = {"user_id": user_id, "amount": 1}

    for _ in range(count):
        try:
            async with session.post(url, json=payload) as response:
                await response.read()
        except Exception as e:
            pass

async def run_scenario_1():
    print(f"\n--- Сценарій 1: {NUM_CLIENTS} клієнтів, РІЗНІ рахунки, по {TRANSACTIONS_PER_CLIENT} транзакцій ---")

    connector = aiohttp.TCPConnector(limit=500) 
    async with aiohttp.ClientSession(connector=connector) as session:
        tasks = []
        start_time = time.time()

        for i in range(NUM_CLIENTS):
            user_id = f"user_{i}"
            tasks.append(make_requests(session, user_id, TRANSACTIONS_PER_CLIENT))

        await asyncio.gather(*tasks)

        end_time = time.time()

        total_requests = NUM_CLIENTS * TRANSACTIONS_PER_CLIENT
        duration = end_time - start_time
        rps = total_requests / duration

        print(f"Тест завершено")
        print(f"Загальний час: {duration:.2f} секунд")
        print(f"Запитів за секунду (RPS): {rps:.2f} запитів/сек")

async def run_scenario_2():
    print(f"\n--- Сценарій 2: {NUM_CLIENTS} клієнтів, ОДИН рахунок, по {TRANSACTIONS_PER_CLIENT} транзакцій ---")

    connector = aiohttp.TCPConnector(limit=500)
    async with aiohttp.ClientSession(connector=connector) as session:
        tasks = []
        start_time = time.time()

        for _ in range(NUM_CLIENTS):
            user_id = "shared_user"
            tasks.append(make_requests(session, user_id, TRANSACTIONS_PER_CLIENT))

        await asyncio.gather(*tasks)

        end_time = time.time()

        total_requests = NUM_CLIENTS * TRANSACTIONS_PER_CLIENT
        duration = end_time - start_time
        rps = total_requests / duration

        print(f"Тест завершено!")
        print(f"Загальний час: {duration:.2f} секунд")
        print(f"Запитів за секунду (RPS): {rps:.2f} запитів/сек")

if __name__ == "__main__":
    asyncio.run(run_scenario_1())
    print("\nОчікування 5 секунд перед наступним тестом, щоб черги встигли обробитись...")
    time.sleep(5)
    asyncio.run(run_scenario_2())
