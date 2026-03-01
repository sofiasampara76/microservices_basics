import hazelcast

def increment_optimistic():
    client = hazelcast.HazelcastClient(cluster_members=["localhost:5701"])
    my_map = client.get_map("optimistic_map")
    key = "counter"
    my_map.put_if_absent(key, 0)

    for _ in range(100):
        while True:
            old_value = my_map.get(key).result()
            new_value = old_value + 1
            if my_map.replace_if_same(key, old_value, new_value).result():
                break
   
    print("Finished Optimistic.")
    client.shutdown()

if __name__ == "__main__":
    increment_optimistic()
