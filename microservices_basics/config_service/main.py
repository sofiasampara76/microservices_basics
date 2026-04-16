import uvicorn
from fastapi import FastAPI
from pydantic import BaseModel
from typing import List, Dict

app = FastAPI()

# Словник для зберігання адрес: {"service_name": ["url1", "url2"]}
registry: Dict[str, List[str]] = {}

class RegisterRequest(BaseModel):
    service_name: str
    url: str

@app.post("/register")
def register_service(req: RegisterRequest):
    if req.service_name not in registry:
        registry[req.service_name] = []

    if req.url not in registry[req.service_name]:
        registry[req.service_name].append(req.url)
        print(f"Registered {req.service_name} at {req.url}")
    
    return {"status": "registered", "services": registry[req.service_name]}

@app.get("/services/{service_name}")
def get_service(service_name: str):
    urls = registry.get(service_name, [])
    return {"urls": urls}

if __name__ == "__main__":
    uvicorn.run(app, host="0.0.0.0", port=8080)
