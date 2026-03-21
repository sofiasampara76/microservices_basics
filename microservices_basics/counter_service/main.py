import uvicorn
from fastapi import FastAPI
from pydantic import BaseModel
from pymongo import MongoClient

app = FastAPI()

client = MongoClient("mongodb://mongodb:27017/")
db = client["microservices_db"]
balances_col = db["balances"]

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
