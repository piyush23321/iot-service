import asyncio
import json
import websockets

TOKEN = "eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9.eyJzdWIiOiJhZG1pbiIsImV4cCI6MTc3NDM4MDU2N30.I5EpixMMtaGE_k9-PPj6dU5R4QnMu-HTonKaYhlezZY"

async def ingest():
    uri = f"ws://localhost:8000/ws/ingest?token={TOKEN}"
    async with websockets.connect(uri) as ws:
        # Send IoT data
        payload = {
            "user_id": "device-001",
            "metric_1": 55.2,
            "metric_2": 120.1,
            "metric_3": 1.1,
            "timestamp": 1711267300
        }
        await ws.send(json.dumps(payload))
        response = await ws.recv()
        print(response)
        # {"status": "ok", "message": "Data ingested"}

asyncio.run(ingest())