import uvicorn
import httpx
import hazelcast
import json
import threading
import time
from fastapi import FastAPI
from pydantic import BaseModel
from pymongo import MongoClient
from contextlib import asynccontextmanager

CONFIG_SERVER_URL = "http://config-server:8080/register"
SERVICE_URL = "http://counter-service:8002/counter"

client = MongoClient("mongodb://mongodb:27017/")
db = client["microservices_db"]
balances_col = db["balances"]

hz_client = hazelcast.HazelcastClient(
    cluster_name="dev",
    cluster_members=[
        "hazelcast-1:5701",
        "hazelcast-2:5701",
        "hazelcast-3:5701"
    ]
)
counter_queue = hz_client.get_queue("counter-queue").blocking()

def queue_listener():
    print("Started listening to counter-queue...")
    while True:
        try:
            message_str = counter_queue.take()
            if message_str:
                message = json.loads(message_str)
                user_id = message.get("user_id")
                amount = message.get("amount")

                balances_col.update_one(
                    {"user_id": user_id},
                    {"$inc": {"balance": amount}},
                    upsert=True
                )
                print(f"Processed message from queue: user_id={user_id}, amount={amount}")
        except Exception as e:
            print(f"Error processing message from queue: {e}")
            time.sleep(1) # Затримка перед наступною спробою у разі помилки

@asynccontextmanager
async def lifespan(app: FastAPI):
    async with httpx.AsyncClient() as client:
        try:
            await client.post(CONFIG_SERVER_URL, json={
                "service_name": "counter-service",
                "url": SERVICE_URL
            })
            print("Successfully registered counter-service on config-server")
        except Exception as e:
            print(f"Failed to register counter-service: {e}")
            
    # Запуск фонового потоку для читання черги
    listener_thread = threading.Thread(target=queue_listener, daemon=True)
    listener_thread.start()
    
    yield

app = FastAPI(lifespan=lifespan)

class BalanceUpdate(BaseModel):
    user_id: str
    amount: int

@app.post("/counter")
def update_balance(request: BalanceUpdate):
    doc = balances_col.find_one_and_update(
        {"user_id": request.user_id},
        {"$inc": {"balance": request.amount}},
        upsert=True,
        return_document=True
    )
    return {"status": "ok", "current_balance": doc["balance"]}

@app.get("/counter")
def get_balances():
    balances = {}
    for doc in balances_col.find():
        balances[doc["user_id"]] = doc["balance"]
    return balances

@app.get("/counter/{user_id}")
def get_user_balance(user_id: str):
    doc = balances_col.find_one({"user_id": user_id})
    balance = doc["balance"] if doc else 0
    return {"balance": balance}

if __name__ == "__main__":
    uvicorn.run(app, host="0.0.0.0", port=8002)
