import uvicorn
from fastapi import FastAPI
from pydantic import BaseModel

app = FastAPI()

# Data: user_id -> balance (int)
balances_map = {}

class BalanceUpdate(BaseModel):
    user_id: str
    amount: int

@app.post("/counter")
def update_balance(request: BalanceUpdate):
    current_balance = balances_map.get(request.user_id, 0)
    new_balance = current_balance + request.amount
    balances_map[request.user_id] = new_balance
    return {"status": "ok", "current_balance": new_balance}

@app.get("/counter")
def get_balances():
    return balances_map

@app.get("/counter/{user_id}")
def get_user_balance(user_id: str):
    return {"balance": balances_map.get(user_id, 0)}

if __name__ == "__main__":
    uvicorn.run(app, host="127.0.0.1", port=8002)
