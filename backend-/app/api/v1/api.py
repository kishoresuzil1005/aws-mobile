from fastapi import APIRouter
from app.api.endpoints import auth, debug, resources, monitoring, incidents, automation, ws, logs_ws

api_router = APIRouter()
api_router.include_router(auth.router, prefix="/auth", tags=["auth"])
api_router.include_router(resources.router, prefix="/resources", tags=["inventory"])
api_router.include_router(monitoring.router, prefix="/monitoring", tags=["monitoring"])
api_router.include_router(incidents.router, prefix="/incidents", tags=["incidents"])
api_router.include_router(automation.router, prefix="/automation", tags=["automation"])
api_router.include_router(debug.router, prefix="/debug", tags=["debug"])
api_router.include_router(ws.router, prefix="/ws", tags=["websocket"])
api_router.include_router(logs_ws.router, prefix="/logs/ws", tags=["logs"])
