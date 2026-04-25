import sys
import asyncio
import json
from pathlib import Path
from fastapi import FastAPI, WebSocket, UploadFile, File, HTTPException
from fastapi.staticfiles import StaticFiles
from fastapi.responses import FileResponse
from ws_manager import manager as ws_manager
from watcher import start_file_watcher
import threading

app = FastAPI()
observer = None

@app.on_event("startup")
async def startup_event():
    """Initialize watcher when server starts."""
    global observer
    # Note: File watcher will be started when a file is loaded
    print("Server started")

@app.get("/")
async def root():
    return FileResponse("static/index.html")

@app.get("/renderer.js")
async def get_renderer():
    return FileResponse("static/renderer.js")

@app.get("/api/file")
async def get_file(path: str):
    try:
        file_path = Path(path)
        if not file_path.exists():
            raise HTTPException(status_code=404, detail="File not found")
        content = file_path.read_text(encoding='utf-8')
        return {"content": content, "path": str(file_path)}
    except Exception as e:
        raise HTTPException(status_code=400, detail=str(e))

@app.post("/api/file")
async def write_file(path: str, content: str):
    try:
        file_path = Path(path)
        file_path.parent.mkdir(parents=True, exist_ok=True)
        file_path.write_text(content, encoding='utf-8')
        return {"success": True, "path": str(file_path)}
    except Exception as e:
        raise HTTPException(status_code=400, detail=str(e))

@app.post("/api/open")
async def open_file(file: UploadFile = File(...)):
    try:
        content = await file.read()
        return {"content": content.decode('utf-8'), "filename": file.filename}
    except Exception as e:
        raise HTTPException(status_code=400, detail=str(e))

@app.websocket("/ws")
async def websocket_endpoint(websocket: WebSocket):
    global observer
    await ws_manager.connect(websocket)

    try:
        while True:
            data = await websocket.receive_text()
            message = json.loads(data)
            msg_type = message.get('type')
            print(f"Received WebSocket message: {msg_type}")

            await ws_manager.handle_message(websocket, message)

            # Start/restart file watcher if we have a file loaded
            if msg_type in ('load', 'save'):
                if ws_manager.current_file:
                    if observer is None:
                        # Start watcher in a background thread
                        loop = asyncio.get_event_loop()
                        observer = start_file_watcher(ws_manager, loop)

    except Exception as e:
        print(f"WebSocket error: {e}")
    finally:
        ws_manager.disconnect(websocket)

if __name__ == "__main__":
    import uvicorn

    # Parse CLI argument if provided
    current_file_path = None
    if len(sys.argv) > 1:
        current_file_path = sys.argv[1]
        print(f"File to load: {current_file_path}")

    # Store file path for WebSocket to load
    if current_file_path:
        ws_manager.current_file = Path(current_file_path)

    uvicorn.run(app, host="127.0.0.1", port=8000)
