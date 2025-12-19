
import os
import io
import time
import logging
import psutil
from datetime import datetime
from typing import Optional

import cv2
import numpy as np
from fastapi import FastAPI, Depends, HTTPException, UploadFile, File, Form, status
from fastapi.security import HTTPBasic, HTTPBasicCredentials
from starlette.responses import JSONResponse

# Import libs
from libs.detect_glare import detect_glare_cv2
from libs.detect_segment_mediapipe import InteractiveObjectSegmentor

# --- Configuration ---
API_KEY = os.getenv("API_KEY", "user123")
ADMIN_API_KEY = os.getenv("ADMIN_API_KEY", "admin123")
LOG_DIR = "logs"

# Ensure logs dir exists
os.makedirs(LOG_DIR, exist_ok=True)

# --- Logging Setup ---
def log_transaction(reference_id, result):
    date_str = datetime.now().strftime("%Y-%m-%d")
    log_file = os.path.join(LOG_DIR, f"{date_str}.log")
    
    timestamp = datetime.now().isoformat()
    log_entry = {
        "timestamp": timestamp,
        "reference_id": reference_id,
        "result": result
    }
    
    # Simple append JSON line
    import json
    with open(log_file, "a") as f:
        f.write(json.dumps(log_entry) + "\n")

# --- FastAPI App ---
app = FastAPI(
    title="Detection API Service",
    description="API for Glare Detection and Interactive Segmentation",
    version="1.0.0"
)

security = HTTPBasic()

# --- Dependencies ---

# Global Segmentor Instance
segmentor = None

@app.on_event("startup")
def startup_event():
    global segmentor
    try:
        segmentor = InteractiveObjectSegmentor()
        print("[-] InteractiveObjectSegmentor initialized.")
    except Exception as e:
        print(f"[!] Warning: Failed to init segmentor: {e}")

def authenticate_user(credentials: HTTPBasicCredentials = Depends(security)):
    if credentials.username == "admin": 
         # Admin can access user routes? Usually yes, or strictly separate.
         # Let's say user routes require API_KEY, admin routes require ADMIN_API_KEY.
         # Here we check if the password provided matches EITHER depending on role?
         # Simplified: Check if password matches API_KEY
         if credentials.password != API_KEY and credentials.password != ADMIN_API_KEY:
             raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Incorrect API Key",
                headers={"WWW-Authenticate": "Basic"},
            )
    else:
        # Default user check
        if credentials.password != API_KEY:
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Incorrect API Key",
                headers={"WWW-Authenticate": "Basic"},
            )
    return credentials.username

def authenticate_admin(credentials: HTTPBasicCredentials = Depends(security)):
    if credentials.password != ADMIN_API_KEY:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Incorrect Admin API Key",
            headers={"WWW-Authenticate": "Basic"},
        )
    return credentials.username

# --- Routes ---

@app.post("/v1/detect-glare")
async def detect_glare(
    file: UploadFile = File(...),
    reference_id: str = Form(...),
    username: str = Depends(authenticate_user)
):
    # Read Image
    contents = await file.read()
    nparr = np.frombuffer(contents, np.uint8)
    image = cv2.imdecode(nparr, cv2.IMREAD_COLOR)
    
    if image is None:
        raise HTTPException(status_code=400, detail="Invalid image file")

    # Process
    try:
        glare_ratio, _, _, glare_boxes = detect_glare_cv2(image)
        h, w = image.shape[:2]
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Processing error: {str(e)}")

    result = {
        "reference_id": reference_id,
        "image": {"w": w, "h": h},
        "glare": float(glare_ratio),
        "results": glare_boxes
    }
    
    # Log
    log_transaction(reference_id, result)
    
    return result

@app.post("/v1/detect-segment")
async def detect_segment(
    file: UploadFile = File(...),
    reference_id: str = Form(...),
    username: str = Depends(authenticate_user)
):
    global segmentor
    if not segmentor:
        raise HTTPException(status_code=503, detail="Segmentor model not initialized or unavailable")

    # Read Image
    contents = await file.read()
    nparr = np.frombuffer(contents, np.uint8)
    image = cv2.imdecode(nparr, cv2.IMREAD_COLOR)

    if image is None:
        raise HTTPException(status_code=400, detail="Invalid image file")

    # Process
    try:
        stats = segmentor.analyze_segmentation(image)
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Segmentation error: {str(e)}")

    response_data = {
        "reference_id": reference_id,
        **stats
    }

    # Log
    log_transaction(reference_id, response_data)

    return response_data

@app.get("/v1/admin/logs")
async def get_logs(
    date: Optional[str] = None,
    username: str = Depends(authenticate_admin)
):
    if not date:
        date = datetime.now().strftime("%Y-%m-%d")
    
    log_file = os.path.join(LOG_DIR, f"{date}.log")
    
    if not os.path.exists(log_file):
        return {"items": []}
        
    items = []
    import json
    try:
        with open(log_file, "r") as f:
            for line in f:
                if line.strip():
                    try:
                        items.append(json.loads(line))
                    except: pass
    except Exception as e:
         raise HTTPException(status_code=500, detail=f"Error reading logs: {str(e)}")

    return {"items": items}

@app.get("/v1/admin/stats")
async def get_stats(username: str = Depends(authenticate_admin)):
    mem = psutil.virtual_memory()
    return {
        "cpuUsed": psutil.cpu_percent(interval=None),
        "cpuAvailable": psutil.cpu_count(logical=True),
        "memoryUsed": mem.percent, # Keep existing field
        "memoryUsedMB": round(mem.used / 1024 / 1024, 2),
        "memoryAvailableMB": round(mem.available / 1024 / 1024, 2)
    }

if __name__ == "__main__":
    import uvicorn
    # Multiprocessing fix for PyInstaller
    from multiprocessing import freeze_support
    freeze_support()
    
    uvicorn.run(app, host="0.0.0.0", port=8000)
