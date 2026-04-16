import uvicorn
import hazelcast
import os
from fastapi import FastAPI
from pydantic import BaseModel
import httpx
from contextlib import asynccontextmanager

instance_name = os.getenv("INSTANCE_NAME", "logging-service")
CONFIG_SERVER_URL = "http://config-server:8080/register"
SERVICE_URL = f"http://{instance_name}:8001/logging"

@asynccontextmanager
async def lifespan(app: FastAPI):
    async with httpx.AsyncClient() as client:
        try:
            await client.post(CONFIG_SERVER_URL, json={
                "service_name": "logging-service",
                "url": SERVICE_URL
            })
            print(f"[{instance_name}] Successfully registered on config-server")
        except Exception as e:
            print(f"[{instance_name}] Failed to register on config-server: {e}")
    yield

app = FastAPI(lifespan=lifespan)

client = hazelcast.HazelcastClient(
    cluster_name="dev",
    cluster_members=[
        "hazelcast-1:5701",
        "hazelcast-2:5701",
        "hazelcast-3:5701"
    ]
)

transactions_map = client.get_map("transactions").blocking()
instance_name = os.getenv("INSTANCE_NAME", "logging-service")

class TransactionRequest(BaseModel):
    uuid: str
    user_id: str
    amount: int

@app.post("/logging")
def log_transaction(request: TransactionRequest):
    print(f"[{instance_name}] Received POST request for UUID: {request.uuid}")
    transactions_map.put(request.uuid, {"user_id": request.user_id, "amount": request.amount})
    return {"status": "ok"}

@app.get("/logging")
def get_all_transactions():
    print(f"[{instance_name}] Received GET request")
    entries = transactions_map.entry_set()
    return dict(entries)

if __name__ == "__main__":
    uvicorn.run(app, host="0.0.0.0", port=8001)
