import uuid
import time
import random
import uvicorn
import httpx
from fastapi import FastAPI, HTTPException
from contextlib import asynccontextmanager
from pydantic import BaseModel
import hazelcast
import json


hz_client = hazelcast.HazelcastClient(
    cluster_name="dev",
    cluster_members=[
        "hazelcast-1:5701",
        "hazelcast-2:5701",
        "hazelcast-3:5701"
    ]
)
counter_queue = hz_client.get_queue("counter-queue").blocking()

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

# Список внутрішніх адрес екземплярів logging-service у мережі Docker
# LOGGING_NODES = [
#     "http://logging-service-1:8001/logging",
#     "http://logging-service-2:8001/logging",
#     "http://logging-service-3:8001/logging"
# ]
COUNTER_URL = "http://counter-service:8002/counter"
CONFIG_SERVER_COUNTER_URL = "http://config-server:8080/services/counter-service"

class TransactionModel(BaseModel):
    user_id: str
    amount: int

CONFIG_SERVER_GET_URL = "http://config-server:8080/services/logging-service"

async def get_logging_nodes():
    """Gets the list of available logging nodes from the config server."""
    try:
        response = await http_client.get(CONFIG_SERVER_GET_URL, timeout=2.0)
        response.raise_for_status()
        return response.json().get("urls", [])
    except Exception as e:
        print(f"Failed to fetch logging nodes from config-server: {e}")
        return []

async def get_counter_url():
    """Gets the URL of the counter-service from the config server."""
    try:
        response = await http_client.get(CONFIG_SERVER_COUNTER_URL, timeout=2.0)
        response.raise_for_status()
        urls = response.json().get("urls", [])
        if urls:
            return urls[0] # Беремо першу доступну адресу
    except Exception as e:
        print(f"Failed to fetch counter-service URL: {e}")
    return "http://counter-service:8002/counter" # Fallback

async def request_logging_service(method: str, json_data=None):
    """Gets the list of available logging nodes from the config server, 
    randomly selects one, and makes a request."""
    nodes = await get_logging_nodes()
    
    if not nodes:
        raise HTTPException(status_code=503, detail="No logging services found in registry")
        
    random.shuffle(nodes)
    
    for node_url in nodes:
        try:
            if method == "POST":
                return await http_client.post(node_url, json=json_data, timeout=2.0)
            if method == "GET":
                return await http_client.get(node_url, timeout=2.0)
        except Exception as e:
            print(f"Node {node_url} is down or slow. Trying next... Error: {e}")
            continue

    raise HTTPException(status_code=503, detail="All logging services are currently unavailable")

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
        balance_resp = await http_client.get(f"{COUNTER_URL}/{user_id}")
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
        counter_resp = await http_client.get(COUNTER_URL)
        balances = counter_resp.json()
        return {"balances": balances}
    except Exception:
        raise HTTPException(status_code=500, detail="Failed to get balances")

if __name__ == "__main__":
    uvicorn.run(app, host="0.0.0.0", port=8000)
