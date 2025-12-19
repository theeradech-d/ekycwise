
# Detection API Service

A Dockerized FastAPI service for Glare Detection and Interactive Segmentation.
This service is built as a compiled binary for deployment, ensuring source code protection and efficiency.

## Features
- **Glare Detection**: Detects glare percentage and locates glare areas.
- **Interactive Segmentation**: Segments the central object and provides detailed zone statistics.
- **Admin Stats**: View server resource usage (CPU/Memory).
- **Transaction Logging**: Logs requests daily.
- **Binary Deployment**: Runs as a single executable inside Docker.
- **Timezone**: Configured to `Asia/Bangkok`.

## Deployment

1. **Build and Run**:
   ```bash
   docker-compose up -d --build
   ```

2. **Configuration**:
   - Set environment variables in `.env` or `docker-compose.yml`:
     - `API_KEY`: Key for detection endpoints (Basic Auth Password).
     - `ADMIN_API_KEY`: Key for admin endpoints (Basic Auth Password).

## API Endpoints

### 1. Detect Glare
- **URL**: `POST /v1/detect-glare`
- **Auth**: Basic Auth (User: `anything`, Pass: `API_KEY`)
- **Body**:
  - `file`: Image file (binary).
  - `reference_id`: String ID.
- **Response**:
  ```json
  {
    "reference_id": "string",
    "image": { "w": 0, "h": 0 },
    "glare": 0.0,
    "results": [
      { "x": 0, "y": 0, "w": 0, "h": 0 }
    ]
  }
  ```

### 2. Detect Segment
- **URL**: `POST /v1/detect-segment`
- **Auth**: Basic Auth (User: `anything`, Pass: `API_KEY`)
- **Body**:
  - `file`: Image file (binary).
  - `reference_id`: String ID.
- **Response**:
  ```json
  {
    "reference_id": "string",
    "image": { "w": 0, "h": 0 },
    "positive_zone": 0.0,
    "negative_zone": 0.0,
    "positive_box": { "x": 0, "y": 0, "w": 0, "h": 0 },
    "negative_box": { "x": 0, "y": 0, "w": 0, "h": 0 }
  }
  ```

### 3. Admin Logs
- **URL**: `GET /v1/admin/logs`
- **Auth**: Basic Auth (User: `admin`, Pass: `ADMIN_API_KEY`)
- **Query**: `date=YYYY-MM-DD` (Optional)

### 4. Admin Stats
- **URL**: `GET /v1/admin/stats`
- **Auth**: Basic Auth (User: `admin`, Pass: `ADMIN_API_KEY`)
- **Response**:
  ```json
  {
    "cpuUsed": 0.0,
    "cpuAvailable": 8,
    "memoryUsed": 0.0,
    "memoryUsedMB": 0.0,
    "memoryAvailableMB": 0.0
  }
  ```

## Documentation
- Swagger UI: `http://localhost:8000/docs`
- ReDoc: `http://localhost:8000/redoc`
