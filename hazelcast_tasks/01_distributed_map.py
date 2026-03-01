import hazelcast
import time

def run_map_task():
    client = hazelcast.HazelcastClient(
        cluster_name="dev",
        cluster_members=["localhost:5701"],
        smart_routing=False
    )

    # Distributed Map
    my_map = client.get_map("capitals")

    print("Writing 1000 values...")
    for i in range(1000):
        my_map.put(i, f"Value-{i}")

    print("Map size:", my_map.size().result())
    print("Waiting... Now go to Management Center and check distribution.")
    print("Then try stopping nodes (docker stop hazelcast-X).")

    # Infinite loop to keep reading and see if data is available when nodes go down
    try:
        while True:
            size = my_map.size().result()
            print(f"Current map size: {size}")
            time.sleep(2)
    except KeyboardInterrupt:
        client.shutdown()

if __name__ == "__main__":
    run_map_task()
