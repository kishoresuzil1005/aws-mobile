from fastapi import APIRouter

api_router = APIRouter()

@api_router.get("/status")
def get_v2_status():
    return {"status": "v2 API is ready for development."}
