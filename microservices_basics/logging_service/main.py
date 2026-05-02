import uvicorn
import hazelcast
import os
from fastapi import FastAPI
from pydantic import BaseModel

HAZELCAST_MEMBERS = os.getenv("HAZELCAST_MEMBERS", "hazelcast:5701").split(",")
instance_name = os.getenv("HOSTNAME", "logging-service") 

app = FastAPI()

client = hazelcast.HazelcastClient(
    cluster_name="dev",
    cluster_members=HAZELCAST_MEMBERS
)
transactions_map = client.get_map("transactions").blocking()

class TransactionRequest(BaseModel):
    uuid: str
    user_id: str
    amount: int

@app.post("/logging")
def log_transaction(request: TransactionRequest):
    print(f"[{instance_name}] Received POST request for UUID: {request.uuid}")
    transactions_map.put(request.uuid, {"user_id": request.user_id, "amount": request.amount})
    return {"status": "ok", "processed_by": instance_name}

@app.get("/logging")
def get_all_transactions():
    print(f"[{instance_name}] Received GET request")
    entries = transactions_map.entry_set()
    return dict(entries)

if __name__ == "__main__":
    uvicorn.run(app, host="0.0.0.0", port=8001)
