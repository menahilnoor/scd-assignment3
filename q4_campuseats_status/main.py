#CampusEats order status spike: polling (/status) vs server-sent events (/stream)
import asyncio
import json
import random
import time
from fastapi import FastAPI
from fastapi.responses import StreamingResponse

app = FastAPI()
STEPS = ["received", "cooking", "ready"]
orders = {i: {"status": "received", "changed_at": time.time()} for i in range(1, 51)}


async def simulator():
    # every order moves received -> cooking -> ready (then a new order starts)
    next_change = {i: time.time() + random.uniform(2, 6) for i in orders}
    while True:
        now = time.time()
        for i, order in orders.items():
            if now >= next_change[i]:
                step = (STEPS.index(order["status"]) + 1) % len(STEPS)
                orders[i] = {"status": STEPS[step], "changed_at": now}
                next_change[i] = now + random.uniform(4, 8)
        await asyncio.sleep(0.1)


@app.on_event("startup")
async def start_simulator():
    asyncio.create_task(simulator())


@app.get("/status/{order_id}")
async def status(order_id: int):
    # polling: the phone calls this every 2 seconds
    return {"order_id": order_id, **orders[order_id]}


@app.get("/stream/{order_id}")
async def stream(order_id: int):
    # SSE: the server pushes an event as soon as the status changes
    async def events():
        last = None
        while True:
            order = orders[order_id]
            if order["changed_at"] != last:
                last = order["changed_at"]
                yield f"data: {json.dumps({'order_id': order_id, **order})}\n\n"
            await asyncio.sleep(0.1)
    return StreamingResponse(events(), media_type="text/event-stream")
