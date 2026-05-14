from fastapi import Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from slowapi.errors import RateLimitExceeded
from slowapi import _rate_limit_exceeded_handler

async def validation_exception_handler(request: Request, exc: RequestValidationError):
    """
    Custom exception handler for formatting Pydantic validation errors nicely.
    """
    errors = exc.errors()
    formatted_errors = []
    
    for error in errors:
        loc = " -> ".join([str(l) for l in error.get("loc", []) if l != "body"])
        formatted_errors.append({
            "field": loc if loc else "body",
            "message": error.get("msg", "")
        })
        
    return JSONResponse(
        status_code=422,
        content={
            "error": "Validation Error",
            "details": formatted_errors
        }
    )

# The slowapi default handler is exposed here for convenience
rate_limit_handler = _rate_limit_exceeded_handler
