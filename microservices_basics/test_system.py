import requests
import time

BASE_URL = "http://localhost:8000"
USER_ID = "test_1"

def test_post_10_transactions():
    print("\n[Test 1] Sending 10 transactions...")
    for i in range(1, 11):
        payload = {"user_id": USER_ID, "amount": 10}
        resp = requests.post(f"{BASE_URL}/transaction", json=payload)
        if resp.status_code == 200:
            print(f"Transaction msg{i} SUCCESS. Balance: {resp.json().get('balance')}")
        else:
            print(f"ERROR {i}: {resp.status_code} - {resp.text}")
        time.sleep(0.5)

def test_get_transactions():
    print("\n[Test 2] Getting transactions...")
    resp = requests.get(f"{BASE_URL}/user/{USER_ID}")
    if resp.status_code == 200:
        data = resp.json()
        tx_count = len(data.get("transactions", {}))
        print(f"Got transactions: {tx_count}")
        print(f"Current balance: {data.get('balance')}")
        return tx_count
    print(f"ERROR READING: {resp.status_code}")
    return 0

if __name__ == "__main__":
    print("=== STARTING TEST ===")

    test_post_10_transactions()
    test_get_transactions()

    print("\n" + "="*50)
    input("[FAULT TOLERANCE TEST]In the terminal, \
execute 'docker stop logging-service-1' and press Enter here...")
    print("\nSending 11th transaction (with logging-service-1 disabled)...")
    resp = requests.post(f"{BASE_URL}/transaction", json={"user_id": USER_ID, "amount": 50})
    print(f"POST Result: {resp.status_code}, Data: {resp.json()}")
    tx_count = test_get_transactions()
    if tx_count == 11:
        print("Fault Tolerance Test passed: \
data written and read despite the disabled node!")

    print("\n" + "="*50)
    input("[FAULT TOLERANCE TEST] In the terminal, \
execute 'docker stop hazelcast-1' and press Enter here...")

    print("\nSending 12th transaction (with hazelcast-1 disabled)...")
    resp = requests.post(f"{BASE_URL}/transaction", json={"user_id": USER_ID, "amount": 50})
    print(f"  -> POST Result: {resp.status_code}, Data: {resp.json()}")
    tx_count = test_get_transactions()
    if tx_count == 12:
        print("Fault Tolerance Test passed: \
data written and read despite the disabled node!")

    print("\n=== TEST COMPLETED ===")
