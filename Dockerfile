
# Stage 1: Builder
FROM python:3.9-slim as builder

# Install system dependencies for build (if any, basic ones usually fine)
# Need binutils for pyinstaller sometimes
RUN apt-get update && apt-get install -y \
    binutils \
    && rm -rf /var/lib/apt/lists/*

WORKDIR /app

# Install dependencies
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

# Copy source code
COPY . .

# Build Binary using PyInstaller
# Hidden imports for FastAPI/Uvicorn/MediaPipe are critical
# uvicorn.logging, uvicorn.loops, etc.
# Also mediapipe data might need explicit handling if not standard.
RUN pyinstaller --onefile --name main \
    --hidden-import=uvicorn.logging \
    --hidden-import=uvicorn.loops \
    --hidden-import=uvicorn.loops.auto \
    --hidden-import=uvicorn.protocols \
    --hidden-import=uvicorn.protocols.http \
    --hidden-import=uvicorn.protocols.http.auto \
    --hidden-import=uvicorn.protocols.websockets \
    --hidden-import=uvicorn.protocols.websockets.auto \
    --hidden-import=uvicorn.lifespan \
    --hidden-import=uvicorn.lifespan.on \
    --hidden-import=multipart \
    --hidden-import=mediapipe \
    --paths=src \
    src/main.py

# Stage 2: Runner (Clean Image)
FROM python:3.9-slim

# Install Runtime Dependencies (OpenCV, MediaPipe needs these) & Timezone
RUN apt-get update && apt-get install -y \
    libgl1 \
    libglib2.0-0 \
    curl \
    tzdata \
    && rm -rf /var/lib/apt/lists/*

# Set Timezone
ENV TZ=Asia/Bangkok

WORKDIR /app

# Copy the binary from builder
COPY --from=builder /app/dist/main .

# Create logs directory (since binary won't include it)
RUN mkdir logs

# Expose port
EXPOSE 8000

# Run the binary
CMD ["./main"]
