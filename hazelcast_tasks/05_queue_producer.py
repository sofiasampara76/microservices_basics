import hazelcast
import time

def produce():
    print("Connecting Producer...")
    client = hazelcast.HazelcastClient(
        cluster_name="dev",
        cluster_members=["localhost:5701"],
        smart_routing=False 
    )

    queue = client.get_queue("bounded-queue")
    queue.clear()

    print("Starting production of 100 items...")
    for i in range(1, 101):
        queue.put(i)
        print(f"Produced: {i}")
        time.sleep(0.1)

    print("Producer finished!")
    client.shutdown()

if __name__ == "__main__":
    produce()
