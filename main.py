from fastapi import FastAPI, Header, HTTPException, Response
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
import time

app = FastAPI()

# Allow browser access
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)

TOTAL_ORDERS = 60
RATE_LIMIT = 16

orders = {}
next_order_id = 1
clients = {}

class Order(BaseModel):
    item: str = "default"

@app.post("/orders", status_code=201)
def create_order(
    order: Order,
    response: Response,
    idempotency_key: str = Header(..., alias="Idempotency-Key")
):
    global next_order_id

    if idempotency_key in orders:
        return orders[idempotency_key]

    result = {
        "id": next_order_id,
        "item": order.item
    }

    orders[idempotency_key] = result
    next_order_id += 1

    return result


@app.get("/orders")
def list_orders(limit: int = 10, cursor: str = "0"):

    start = int(cursor)

    end = min(start + limit, TOTAL_ORDERS)

    items = []

    for i in range(start + 1, end + 1):
        items.append({"id": i})

    next_cursor = None

    if end < TOTAL_ORDERS:
        next_cursor = str(end)

    return {
        "items": items,
        "next_cursor": next_cursor
    }


@app.middleware("http")
async def rate_limit(request, call_next):

    client = request.headers.get("X-Client-Id", "default")

    now = time.time()

    history = clients.get(client, [])

    history = [x for x in history if now - x < 10]

    if len(history) >= RATE_LIMIT:

        response = Response(status_code=429)

        response.headers["Retry-After"] = "10"

        return response

    history.append(now)

    clients[client] = history

    return await call_next(request)