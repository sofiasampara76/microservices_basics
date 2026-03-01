import hazelcast
import threading

def increment_without_lock():
    client = hazelcast.HazelcastClient(cluster_members=["localhost:5701"])
    my_map = client.get_map("race_map")
    key = "counter"

    my_map.put_if_absent(key, 0)

    for _ in range(10000):
        val = my_map.get(key).result()
        val += 1
        my_map.put(key, val)

    print("Finished.")
    client.shutdown()

if __name__ == "__main__":
    increment_without_lock()
