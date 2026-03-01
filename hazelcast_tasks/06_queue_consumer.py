import hazelcast
import time
import random

def consume():
    print("Connecting Consumer...")
    client = hazelcast.HazelcastClient(
        cluster_name="dev",
        cluster_members=["localhost:5701"],
        smart_routing=False
    )

    queue = client.get_queue("bounded-queue")

    print("Waiting for items...")
    while True:
        item = queue.take().result()
        print(f"Consumed: {item}")
        time.sleep(0.5)

if __name__ == "__main__":
    consume()
