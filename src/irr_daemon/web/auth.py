import bcrypt
import jwt
from datetime import datetime, timedelta
from typing import Optional

from fastapi import Depends, HTTPException, status, Query
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials

from irr_daemon.config import settings

security = HTTPBearer(auto_error=False)

_audit_logger = None


def set_audit_logger(audit_logger):
    global _audit_logger
    _audit_logger = audit_logger


def hash_password(password: str) -> str:
    return bcrypt.hashpw(password.encode(), bcrypt.gensalt()).decode()


def verify_password(password: str, password_hash: str) -> bool:
    return bcrypt.checkpw(password.encode(), password_hash.encode())


def create_token(user_id: int, username: str, role: str) -> str:
    payload = {
        "sub": str(user_id),
        "username": username,
        "role": role,
        "exp": datetime.utcnow() + timedelta(minutes=settings.jwt_expire_minutes),
        "iat": datetime.utcnow(),
    }
    return jwt.encode(payload, settings.jwt_secret, algorithm=settings.jwt_algorithm)


def decode_token(token: str) -> dict:
    try:
        return jwt.decode(token, settings.jwt_secret, algorithms=[settings.jwt_algorithm])
    except jwt.ExpiredSignatureError:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Token expired")
    except jwt.InvalidTokenError:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid token")


async def get_current_user(
    credentials: Optional[HTTPAuthorizationCredentials] = Depends(security),
    token: Optional[str] = Query(None),
) -> dict:
    # For SSE/EventSource support, also accept token via query parameter
    if credentials is None and token is None:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Not authenticated")
    return decode_token(token or credentials.credentials)


def require_role(required_role: str):
    async def role_checker(current_user: dict = Depends(get_current_user)) -> dict:
        role_order = {"admin": 3, "operator": 2, "viewer": 1}
        user_role = current_user.get("role", "")
        if role_order.get(user_role, 0) < role_order.get(required_role, 0):
            if _audit_logger:
                await _audit_logger.log(
                    user_id=int(current_user.get("sub", 0)) or None,
                    username=current_user.get("username", "unknown"),
                    action="unauthorized_access",
                    resource_type="role",
                    resource_id=required_role,
                    details=f"User with role '{user_role}' attempted action requiring '{required_role}'",
                )
            raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Insufficient permissions")
        return current_user
    return role_checker