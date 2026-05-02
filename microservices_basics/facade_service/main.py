import uuid
import time
import uvicorn
import httpx
import os
from fastapi import FastAPI, HTTPException
from contextlib import asynccontextmanager
from pydantic import BaseModel
import hazelcast
import json

# Конфігурація з середовища K8s
HAZELCAST_MEMBERS = os.getenv("HAZELCAST_MEMBERS", "hazelcast:5701").split(",")
QUEUE_NAME = os.getenv("QUEUE_NAME", "counter-queue")
LOGGING_SERVICE_URL = os.getenv("LOGGING_SERVICE_URL", "http://logging-service:8001/logging")
COUNTER_SERVICE_URL = os.getenv("COUNTER_SERVICE_URL", "http://counter-service:8002/counter")

hz_client = hazelcast.HazelcastClient(
    cluster_name="dev",
    cluster_members=HAZELCAST_MEMBERS
)
counter_queue = hz_client.get_queue(QUEUE_NAME).blocking()

metrics = {
    "total_logging_time": 0.0,
    "total_counter_time": 0.0,
    "request_count": 0
}

http_client = None

@asynccontextmanager
async def lifespan(app: FastAPI):
    global http_client
    http_client = httpx.AsyncClient()
    yield
    await http_client.aclose()

app = FastAPI(lifespan=lifespan)

class TransactionModel(BaseModel):
    user_id: str
    amount: int

# Ця функція тепер дуже проста, бо балансування робить сам K8s
async def request_logging_service(method: str, json_data=None):
    try:
        if method == "POST":
            return await http_client.post(LOGGING_SERVICE_URL, json=json_data, timeout=5.0)
        if method == "GET":
            return await http_client.get(LOGGING_SERVICE_URL, timeout=5.0)
    except Exception as e:
        print(f"Logging service request failed: {e}")
        raise HTTPException(status_code=503, detail="Logging service unavailable")

@app.post("/transaction")
async def process_transaction(request: TransactionModel):
    trans_id = str(uuid.uuid4())
    start_log = time.time()

    try:
        await request_logging_service("POST", {
            "uuid": trans_id,
            "user_id": request.user_id,
            "amount": request.amount
        })
    except Exception as e:
        print(f"Logging failed: {e}")
        pass
    
    end_log = time.time()
    start_count = time.time()
    
    try:
        message = json.dumps({
            "user_id": request.user_id,
            "amount": request.amount
        })
        counter_queue.put(message)
        current_balance = None
    except Exception as e:
        print(f"Queue operation failed: {e}")
        raise HTTPException(status_code=500, detail="Failed to put message in queue")
        
    end_count = time.time()

    metrics["total_logging_time"] += (end_log - start_log)
    metrics["total_counter_time"] += (end_count - start_count)
    metrics["request_count"] += 1

    return {"transaction_id": trans_id, "balance": current_balance, "status": "processing"}

@app.get("/stats")
def get_stats():
    count = metrics["request_count"]
    if count == 0:
        return {"msg": "No requests yet"}

    total_time = metrics["total_logging_time"] + metrics["total_counter_time"]
    percent = (metrics["total_logging_time"] / total_time) * 100 if total_time > 0 else 0

    return {
        "total_requests": count,
        "avg_logging_latency": metrics["total_logging_time"] / count,
        "avg_counter_latency": metrics["total_counter_time"] / count,
        "logging_contribution_percent": percent
    }

@app.get("/user/{user_id}")
async def get_user_info(user_id: str):
    try:
        balance_resp = await http_client.get(f"{COUNTER_SERVICE_URL}/{user_id}")
        balance_data = balance_resp.json()
    except Exception:
        balance_data = {"balance": 0}

    try:
        logging_resp = await request_logging_service("GET")
        all_transactions = logging_resp.json()
        user_transactions = {
            tid: t for tid, t in all_transactions.items() 
            if t.get("user_id") == user_id
        }
    except Exception:
        user_transactions = {}

    return {
        "user_id": user_id,
        "balance": balance_data.get("balance"),
        "transactions": user_transactions
    }

@app.get("/accounts")
async def get_all_accounts():
    try:
        counter_resp = await http_client.get(COUNTER_SERVICE_URL)
        balances = counter_resp.json()
        return {"balances": balances}
    except Exception:
        raise HTTPException(status_code=500, detail="Failed to get balances")

if __name__ == "__main__":
    uvicorn.run(app, host="0.0.0.0", port=8000)
