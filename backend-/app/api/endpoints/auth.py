from datetime import timedelta
from typing import Any
import uuid

from fastapi import APIRouter, Depends, HTTPException, status, Request
from fastapi.security import OAuth2PasswordRequestForm
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.future import select

from app.api.deps import get_db, get_current_user
from app.core.config import settings
from app.core.security import (
    create_access_token,
    create_refresh_token,
    get_password_hash,
    verify_password,
)
from app.models.user import User
from app.models.session import Session as DBSession
from app.schemas.user import UserCreate, User as UserSchema
from app.schemas.token import Token, RefreshTokenRequest, PasswordResetRequest
from app.services.email import send_password_reset_email
from app.core.rate_limit import limiter

router = APIRouter()

@router.post("/register", response_model=UserSchema, status_code=status.HTTP_201_CREATED)
@limiter.limit("5/minute")
async def register(request: Request, user_in: UserCreate, db: AsyncSession = Depends(get_db)) -> Any:
    """
    Create new user.
    """
    result = await db.execute(select(User).where(User.email == user_in.email))
    user = result.scalars().first()
    if user:
        raise HTTPException(
            status_code=400,
            detail="The user with this email already exists in the system.",
        )
    
    user_data = user_in.model_dump()
    hashed_password = get_password_hash(user_data.pop("password"))
    
    db_user = User(**user_data, hashed_password=hashed_password)
    db.add(db_user)
    await db.commit()
    await db.refresh(db_user)
    return db_user

@router.post("/login", response_model=Token)
@limiter.limit("10/minute")
async def login(
    request: Request, db: AsyncSession = Depends(get_db), form_data: OAuth2PasswordRequestForm = Depends()
) -> Any:
    """
    OAuth2 compatible token login, get an access token for future requests.
    """
    result = await db.execute(select(User).where(User.email == form_data.username))
    user = result.scalars().first()
    
    if not user or not verify_password(form_data.password, user.hashed_password):
        raise HTTPException(status_code=400, detail="Incorrect email or password")
    elif not user.is_active:
        raise HTTPException(status_code=400, detail="Inactive user")
        
    access_token_expires = timedelta(minutes=settings.ACCESS_TOKEN_EXPIRE_MINUTES)
    access_token = create_access_token(
        user.id, expires_delta=access_token_expires
    )
    refresh_token = create_refresh_token(user.id)
    
    # Store session in DB
    from datetime import datetime, timezone
    expire_at = datetime.now(timezone.utc) + timedelta(days=settings.REFRESH_TOKEN_EXPIRE_DAYS)
    db_session = DBSession(
        user_id=user.id,
        refresh_token=refresh_token,
        expires_at=expire_at
    )
    db.add(db_session)
    await db.commit()
    
    return {
        "access_token": access_token,
        "refresh_token": refresh_token,
        "token_type": "bearer",
    }

@router.post("/refresh", response_model=Token)
async def refresh_token(
    request: RefreshTokenRequest, db: AsyncSession = Depends(get_db)
) -> Any:
    """
    Refresh tokens.
    """
    result = await db.execute(
        select(DBSession).where(DBSession.refresh_token == request.refresh_token)
    )
    db_session = result.scalars().first()
    
    from datetime import datetime, timezone
    if not db_session or db_session.is_revoked or db_session.expires_at < datetime.now(timezone.utc):
        raise HTTPException(status_code=401, detail="Invalid or expired refresh token")
        
    user_id = db_session.user_id
    
    # Generate new tokens
    access_token_expires = timedelta(minutes=settings.ACCESS_TOKEN_EXPIRE_MINUTES)
    access_token = create_access_token(user_id, expires_delta=access_token_expires)
    new_refresh_token = create_refresh_token(user_id)
    
    # Revoke old session and create new one
    db_session.is_revoked = True
    
    expire_at = datetime.now(timezone.utc) + timedelta(days=settings.REFRESH_TOKEN_EXPIRE_DAYS)
    new_db_session = DBSession(
        user_id=user_id,
        refresh_token=new_refresh_token,
        expires_at=expire_at
    )
    db.add(new_db_session)
    await db.commit()
    
    return {
        "access_token": access_token,
        "refresh_token": new_refresh_token,
        "token_type": "bearer",
    }

@router.post("/reset-password", status_code=202)
async def reset_password(
    request: PasswordResetRequest, db: AsyncSession = Depends(get_db)
) -> Any:
    """
    Password Recovery.
    """
    result = await db.execute(select(User).where(User.email == request.email))
    user = result.scalars().first()
    
    if user:
        reset_token = str(uuid.uuid4()) # In real app, store this with expiration
        try:
            send_password_reset_email(user.email, reset_token)
        except Exception as e:
            # Log the error but don't expose email existence via 500
            print(f"Failed to send email: {e}")
            
    return {"msg": "If an account with that email exists, we sent a password reset link."}
