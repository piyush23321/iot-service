# IoT Data Ingestion & Streaming Service

A production-ready REST + WebSocket API for ingesting, storing, and streaming IoT sensor data. Built with FastAPI, MongoDB (Motor async driver), and JWT authentication.

---

## Table of Contents

- [Overview](#overview)
- [Architecture](#architecture)
- [Quick Start](#quick-start)
- [Authentication Flow](#authentication-flow)
- [API Reference](#api-reference)
  - [Health Check](#health-check)
  - [Auth Endpoints](#auth-endpoints)
  - [User Management Endpoints](#user-management-endpoints)
  - [IoT Data Endpoints](#iot-data-endpoints)
  - [WebSocket Endpoints](#websocket-endpoints)
- [WebSocket Usage Examples](#websocket-usage-examples)
- [Design Decisions](#design-decisions)

---

## Overview

This service provides:

- **JWT-based authentication** — signup/login to receive a Bearer token used on all protected routes.
- **User management** — create and manage IoT device users with active/inactive status.
- **IoT data ingestion** — ingest timestamped sensor readings (metric_1, metric_2, optional metric_3) via HTTP POST or WebSocket.
- **Real-time streaming** — subscribe to a user's data stream via WebSocket; every new ingestion is pushed instantly to all active subscribers.
- **Historical queries** — retrieve the latest record or paginated history for any active user.

---

## Architecture

```
┌─────────────────────────────────────────────────────────┐
│                        FastAPI App                      │
│                                                         │
│  /auth/*        → Auth Router (signup, login)           │
│  /users/*       → Users Router (CRUD)                   │
│  /iot/*         → IoT Router (ingest, latest, history)  │
│  /ws/ingest     → WebSocket ingest endpoint             │
│  /ws/subscribe  → WebSocket subscribe endpoint          │
│                                                         │
│          ConnectionManager (in-memory pub/sub)          │
└───────────────────────┬─────────────────────────────────┘
                        │ async (Motor)
                ┌───────▼───────┐
                │   MongoDB     │
                │  collections: │
                │  - auth_users │
                │  - users      │
                │  - iot_data   │
                └───────────────┘
```

---

## Quick Start

### Prerequisites

- Docker and Docker Compose

### Run with Docker Compose

```bash
git clone <repo-url>
cd iot-service

# Copy environment file (already configured for Docker networking)
cp .env.example .env

# Start all services
docker-compose up --build
```

The API will be available at `http://localhost:8000`.

Interactive API docs: `http://localhost:8000/docs`

### Run locally (without Docker)

```bash
# Requires Python 3.11+ and a running MongoDB instance
pip install -r requirements.txt

# Update .env to point to your local MongoDB
MONGODB_URL=mongodb://localhost:27017

uvicorn app.main:app --reload --host 0.0.0.0 --port 8000
```

---

## Authentication Flow

All endpoints except `/health`, `/auth/signup`, and `/auth/login` require a valid JWT Bearer token.

```
1. POST /auth/signup   → create account with username + password
2. POST /auth/login    → receive { access_token, token_type }
3. Use token in header: Authorization: Bearer <access_token>
```

Tokens expire after 60 minutes (configurable via `ACCESS_TOKEN_EXPIRE_MINUTES`).

WebSocket endpoints accept the token as a query parameter: `?token=<access_token>`

---

## API Reference

### Health Check

#### `GET /health`

Returns service health status. No authentication required.

```bash
curl http://localhost:8000/health
```

**Response:**
```json
{"status": "ok"}
```

---

### Auth Endpoints

#### `POST /auth/signup`

Create a new account.

```bash
curl -X POST http://localhost:8000/auth/signup \
  -H "Content-Type: application/json" \
  -d '{"username": "admin", "password": "secret123"}'
```

**Response (201):**
```json
{"message": "Account created successfully"}
```

**Error (400) — username already exists:**
```json
{"detail": "Username already exists"}
```

---

#### `POST /auth/login`

Authenticate and receive a JWT token.

```bash
curl -X POST http://localhost:8000/auth/login \
  -H "Content-Type: application/json" \
  -d '{"username": "admin", "password": "secret123"}'
```

**Response (200):**
```json
{
  "access_token": "eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9...",
  "token_type": "bearer"
}
```

**Error (401) — invalid credentials:**
```json
{"detail": "Invalid username or password"}
```

---

### User Management Endpoints

All user endpoints require `Authorization: Bearer <token>`.

#### `POST /users`

Create an IoT user (represents a device or data source).

```bash
TOKEN="eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9..."

curl -X POST http://localhost:8000/users \
  -H "Authorization: Bearer $TOKEN" \
  -H "Content-Type: application/json" \
  -d '{"user_id": "device-001", "name": "Temperature Sensor A", "status": "active"}'
```

**Response (201):**
```json
{
  "user_id": "device-001",
  "name": "Temperature Sensor A",
  "status": "active"
}
```

**Error (409) — user_id already exists:**
```json
{"detail": "User with user_id 'device-001' already exists"}
```

---

#### `GET /users/{user_id}`

Retrieve a user by their user_id.

```bash
curl http://localhost:8000/users/device-001 \
  -H "Authorization: Bearer $TOKEN"
```

**Response (200):**
```json
{
  "user_id": "device-001",
  "name": "Temperature Sensor A",
  "status": "active"
}
```

**Error (404):**
```json
{"detail": "User not found"}
```

---

#### `PUT /users/{user_id}`

Update a user's name and/or status. Only provided fields are updated.

```bash
curl -X PUT http://localhost:8000/users/device-001 \
  -H "Authorization: Bearer $TOKEN" \
  -H "Content-Type: application/json" \
  -d '{"status": "inactive"}'
```

**Response (200):**
```json
{
  "user_id": "device-001",
  "name": "Temperature Sensor A",
  "status": "inactive"
}
```

---

### IoT Data Endpoints

All IoT endpoints require `Authorization: Bearer <token>`. Data ingestion and retrieval only work for **active** users.

#### `POST /iot/data`

Ingest a new IoT data record.

- `metric_1`: float, 0–100 (required)
- `metric_2`: float, 0–200 (required)
- `metric_3`: float (optional)
- `timestamp`: Unix timestamp in seconds, must not be in the future

```bash
curl -X POST http://localhost:8000/iot/data \
  -H "Authorization: Bearer $TOKEN" \
  -H "Content-Type: application/json" \
  -d '{
    "user_id": "device-001",
    "metric_1": 72.5,
    "metric_2": 150.3,
    "metric_3": 0.85,
    "timestamp": 1711267200
  }'
```

**Response (201):**
```json
{
  "user_id": "device-001",
  "metric_1": 72.5,
  "metric_2": 150.3,
  "metric_3": 0.85,
  "timestamp": 1711267200
}
```

**Error (404) — user not found:**
```json
{"detail": "User 'device-001' not found"}
```

**Error (400) — user inactive:**
```json
{"detail": "User 'device-001' is not active"}
```

**Error (422) — validation failure (e.g. future timestamp or out-of-range metric):**
```json
{
  "detail": [
    {
      "loc": ["body", "timestamp"],
      "msg": "Value error, timestamp must not be in the future",
      "type": "value_error"
    }
  ]
}
```

---

#### `GET /users/{user_id}/iot/latest`

Get the most recent IoT record for a user.

```bash
curl http://localhost:8000/users/device-001/iot/latest \
  -H "Authorization: Bearer $TOKEN"
```

**Response (200):**
```json
{
  "user_id": "device-001",
  "metric_1": 72.5,
  "metric_2": 150.3,
  "metric_3": 0.85,
  "timestamp": 1711267200
}
```

**Error (404) — no data yet:**
```json
{"detail": "No data found for this user"}
```

---

#### `GET /users/{user_id}/iot/history`

Get historical records for a user, sorted newest first.

Query parameters:
- `limit` (optional): number of records to return, 1–500, default 50

```bash
curl "http://localhost:8000/users/device-001/iot/history?limit=10" \
  -H "Authorization: Bearer $TOKEN"
```

**Response (200):**
```json
[
  {
    "user_id": "device-001",
    "metric_1": 72.5,
    "metric_2": 150.3,
    "metric_3": 0.85,
    "timestamp": 1711267200
  },
  {
    "user_id": "device-001",
    "metric_1": 68.1,
    "metric_2": 142.0,
    "metric_3": null,
    "timestamp": 1711263600
  }
]
```

---

### WebSocket Endpoints

Both WebSocket endpoints require a valid JWT token passed as a query parameter.

#### `WS /ws/ingest?token=<token>`

Stream IoT data ingestion over a persistent WebSocket connection. Each message sent by the client is a JSON object identical to the HTTP `POST /iot/data` body.

#### `WS /ws/subscribe?user_id=<user_id>&token=<token>`

Subscribe to real-time data updates for a specific user. Whenever new data is ingested for that user (via HTTP or WebSocket), a push message is sent to all active subscribers.

---

## WebSocket Usage Examples

### WebSocket Ingest (`/ws/ingest`)

Using Python `websockets` library:

```python
import asyncio
import json
import websockets

TOKEN = "eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9..."

async def ingest():
    uri = f"ws://localhost:8000/ws/ingest?token={TOKEN}"
    async with websockets.connect(uri) as ws:
        # Send IoT data
        payload = {
            "user_id": "device-001",
            "metric_1": 55.2,
            "metric_2": 120.0,
            "metric_3": 1.1,
            "timestamp": 1711267300
        }
        await ws.send(json.dumps(payload))
        response = await ws.recv()
        print(response)
        # {"status": "ok", "message": "Data ingested"}

asyncio.run(ingest())
```

Sending invalid data returns an error message without closing the connection:

```python
# Bad payload — metric_1 out of range
await ws.send(json.dumps({"user_id": "device-001", "metric_1": 999, "metric_2": 10, "timestamp": 1711267300}))
response = await ws.recv()
# {"error": "...validation error details..."}
```

---

### WebSocket Subscribe (`/ws/subscribe`)

```python
import asyncio
import json
import websockets

TOKEN = "eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9..."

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
```

Multiple clients can subscribe to the same `user_id` simultaneously. All subscribers receive the broadcast.

---

### Combined Example: Subscriber + Ingester

```python
import asyncio
import json
import time
import websockets

TOKEN = "eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9..."

async def subscriber():
    uri = f"ws://localhost:8000/ws/subscribe?user_id=device-001&token={TOKEN}"
    async with websockets.connect(uri) as ws:
        async for message in ws:
            print("RECEIVED:", json.loads(message))

async def ingester():
    await asyncio.sleep(1)  # let subscriber connect first
    uri = f"ws://localhost:8000/ws/ingest?token={TOKEN}"
    async with websockets.connect(uri) as ws:
        for i in range(3):
            payload = {
                "user_id": "device-001",
                "metric_1": float(i * 10),
                "metric_2": float(i * 20),
                "timestamp": int(time.time()) - i
            }
            await ws.send(json.dumps(payload))
            print("SENT:", await ws.recv())
            await asyncio.sleep(1)

async def main():
    await asyncio.gather(subscriber(), ingester())

asyncio.run(main())
```

---

## Design Decisions

### 1. Async-first with Motor

All database operations use `motor` (the async MongoDB driver) to avoid blocking the event loop. This allows the FastAPI server to handle many concurrent connections — especially important for WebSocket subscribers.

### 2. In-memory ConnectionManager for pub/sub

The `ConnectionManager` uses a simple `defaultdict(list)` mapping `user_id` to active WebSocket connections. When new IoT data arrives, it broadcasts to all subscribers in O(n) where n is the number of subscribers per user. Dead connections are detected on send failure and cleaned up automatically.

**Trade-off:** This works correctly only for a single-process deployment. For horizontal scaling across multiple instances, a message broker (Redis Pub/Sub, Kafka) would replace the in-memory manager.

### 3. Separation of IoT users from auth users

The `auth_users` collection stores API credentials (username/password). The `users` collection stores IoT device/source entities (`user_id`, `name`, `status`). These are intentionally separate: an API operator can manage many IoT device records with a single auth account.

### 4. Timestamp validation in the model layer

The `IoTDataIngest` model's `@field_validator` on `timestamp` rejects future timestamps at the Pydantic layer before any database write. This keeps validation logic co-located with the schema, not scattered in route handlers.

### 5. WebSocket authentication via query parameter

The WebSocket protocol does not support custom headers during the handshake from browser clients. Passing the JWT as a `?token=` query parameter is the standard workaround. The token is validated before the connection is accepted; invalid tokens result in a `1008 Policy Violation` close code.

### 6. Graceful dead connection cleanup

Rather than maintaining heartbeat timers, dead WebSocket connections are detected lazily on the next broadcast attempt. Failed `send_text` calls are caught and those connections are removed after the broadcast loop. This avoids extra overhead for connections that are never written to.

### 7. MongoDB document structure

IoT data documents mirror the Pydantic model fields exactly with no transformation. The `_id` field generated by MongoDB is excluded from API responses by using explicit field mapping in `IoTDataResponse`. Indexes on `(user_id, timestamp)` should be added in production for efficient latest/history queries.

```javascript
// Recommended MongoDB indexes
db.iot_data.createIndex({ user_id: 1, timestamp: -1 })
db.users.createIndex({ user_id: 1 }, { unique: true })
db.auth_users.createIndex({ username: 1 }, { unique: true })
```
