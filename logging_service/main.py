import uvicorn
from fastapi import FastAPI
from pydantic import BaseModel

app = FastAPI()

# Data: UUID -> {user_id, amount}
transactions_map = {}

class TransactionRequest(BaseModel):
    uuid: str
    user_id: str
    amount: int

@app.post("/logging")
def log_transaction(request: TransactionRequest):
    # Save the transaction in the in-memory map
    transactions_map[request.uuid] = {"user_id": request.user_id, "amount": request.amount}
    return {"status": "ok"}

@app.get("/logging")
def get_all_transactions():
    return transactions_map

if __name__ == "__main__":
    uvicorn.run(app, host="127.0.0.1", port=8001)
