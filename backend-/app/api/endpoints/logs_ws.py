from fastapi import APIRouter, WebSocket, WebSocketDisconnect
from typing import List
import json
import asyncio
from app.services.aws.logs import get_recent_logs, analyze_log_error

router = APIRouter()

class LogConnectionManager:
    def __init__(self):
        self.active_connections: List[WebSocket] = []

    async def connect(self, websocket: WebSocket):
        await websocket.accept()
        self.active_connections.append(websocket)

    def disconnect(self, websocket: WebSocket):
        if websocket in self.active_connections:
            self.active_connections.remove(websocket)

    async def send_personal_message(self, message: dict, websocket: WebSocket):
        await websocket.send_text(json.dumps(message))

log_manager = LogConnectionManager()

@router.websocket("/{instance_id}")
async def websocket_logs_endpoint(websocket: WebSocket, instance_id: str):
    await log_manager.connect(websocket)
    try:
        # Fetch initial logs
        initial_logs = get_recent_logs(instance_id)
        for log in initial_logs:
            # Inject AI Analysis if it's an error
            analysis = analyze_log_error(log["message"])
            if analysis:
                log["ai_analysis"] = analysis
            
            await log_manager.send_personal_message(log, websocket)
            await asyncio.sleep(0.5) # Simulate streaming effect
        
        # Keep connection open and simulate ongoing logs
        while True:
            await asyncio.sleep(5)
            ping_log = {
                "timestamp": "Now", 
                "message": "Keep-alive ping from server...", 
                "level": "INFO"
            }
            await log_manager.send_personal_message(ping_log, websocket)

    except WebSocketDisconnect:
        log_manager.disconnect(websocket)
