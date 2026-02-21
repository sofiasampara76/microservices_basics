import uuid
import time
import uvicorn
import httpx
from fastapi import FastAPI, HTTPException
from contextlib import asynccontextmanager
from pydantic import BaseModel

# Metrics variables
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

LOGGING_URL = "http://logging-service:8001/logging"
COUNTER_URL = "http://counter-service:8002/counter"

class TransactionModel(BaseModel):
    user_id: str
    amount: int

@app.post("/transaction")
async def process_transaction(request: TransactionModel):
    trans_id = str(uuid.uuid4())
    start_log = time.time()
    
    try:
        await http_client.post(LOGGING_URL, json={
            "uuid": trans_id,
            "user_id": request.user_id,
            "amount": request.amount
        })
    except Exception:
        pass
    end_log = time.time()
    
    start_count = time.time()
    try:
        counter_resp = await http_client.post(COUNTER_URL, json={
            "user_id": request.user_id,
            "amount": request.amount
        })
        data = counter_resp.json()
        current_balance = data.get("current_balance")
    except Exception:
        raise HTTPException(status_code=500, detail="Counter failed")
    end_count = time.time()

    metrics["total_logging_time"] += (end_log - start_log)
    metrics["total_counter_time"] += (end_count - start_count)
    metrics["request_count"] += 1

    return {"transaction_id": trans_id, "balance": current_balance}

@app.get("/stats")
def get_stats():
    """Specific stats about the performance of logging vs counter"""
    count = metrics["request_count"]
    if count == 0:
        return {"msg": "No requests yet"}

    return {
        "total_requests": count,
        "avg_logging_latency": metrics["total_logging_time"] / count,
        "avg_counter_latency": metrics["total_counter_time"] / count,
        "logging_contribution_percent": (metrics["total_logging_time"] / (metrics["total_logging_time"] + metrics["total_counter_time"])) * 100
    }

@app.get("/user/{user_id}")
async def get_user_info(user_id: str):
    try:
        balance_resp = await http_client.get(f"{COUNTER_URL}/{user_id}")
        balance_data = balance_resp.json()
    except:
        balance_data = {"balance": 0}

    try:
        logging_resp = await http_client.get(LOGGING_URL)
        all_transactions = logging_resp.json()
        user_transactions = {
            tid: t for tid, t in all_transactions.items() 
            if t.get("user_id") == user_id
        }
    except:
        user_transactions = {}

    return {
        "user_id": user_id,
        "balance": balance_data.get("balance"),
        "transactions": user_transactions
    }

@app.get("/accounts")
async def get_all_accounts():
    try:
        counter_resp = await http_client.get(COUNTER_URL)
        balances = counter_resp.json()
        return {"balances": balances}
    except Exception as e:
        raise HTTPException(status_code=500, detail="Failed to get balances")

if __name__ == "__main__":
    uvicorn.run(app, host="0.0.0.0", port=8000)
