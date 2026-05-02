import uvicorn
import httpx
import hazelcast
import json
import threading
import time
import os
from fastapi import FastAPI
from pydantic import BaseModel
from pymongo import MongoClient
from contextlib import asynccontextmanager

MONGO_URL = os.getenv("MONGO_URL", "mongodb://mongodb:27017/")
HAZELCAST_MEMBERS = os.getenv("HAZELCAST_MEMBERS", "hazelcast:5701").split(",")
QUEUE_NAME = os.getenv("QUEUE_NAME", "counter-queue")

client = MongoClient(MONGO_URL)
db = client["microservices_db"]
balances_col = db["balances"]

hz_client = hazelcast.HazelcastClient(
    cluster_name="dev",
    cluster_members=HAZELCAST_MEMBERS
)
counter_queue = hz_client.get_queue(QUEUE_NAME).blocking()

def queue_listener():
    print(f"Started listening to {QUEUE_NAME}...")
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
            time.sleep(1)

@asynccontextmanager
async def lifespan(app: FastAPI):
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
