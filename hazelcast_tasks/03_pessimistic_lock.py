import hazelcast

def increment_pessimistic():
    client = hazelcast.HazelcastClient(cluster_members=["localhost:5701"])
    my_map = client.get_map("pessimistic_map")
    key = "counter"
    my_map.put_if_absent(key, 0)

    for _ in range(100):
        my_map.lock(key).result()
        try:
            val = my_map.get(key).result()
            val += 1
            my_map.put(key, val)
        finally:
            my_map.unlock(key).result()

    print("Finished Pessimistic.")
    client.shutdown()

if __name__ == "__main__":
    increment_pessimistic()
