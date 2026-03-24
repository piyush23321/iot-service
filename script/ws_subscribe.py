import asyncio
import json
import websockets

TOKEN = "eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9.eyJzdWIiOiJhZG1pbiIsImV4cCI6MTc3NDM4MDU2N30.I5EpixMMtaGE_k9-PPj6dU5R4QnMu-HTonKaYhlezZY"

async def subscribe():
    uri = f"ws://localhost:8000/ws/subscribe?user_id=device-001&token={TOKEN}"
    async with websockets.connect(uri) as ws:
        print("Subscribed. Waiting for data...")
        async for message in ws:
            event = json.loads(message)
            print(event)
            # {
            #   "event": "NEW_DATA",
            #   "data": {
            #     "metric_1": 55.2,
            #     "metric_2": 120.0,
            #     "metric_3": 1.1,
            #     "timestamp": 1711267300
            #   }
            # }

asyncio.run(subscribe())