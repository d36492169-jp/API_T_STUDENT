from datetime import datetime, timedelta, timezone
import os

import bcrypt
from fastapi import Depends, HTTPException, status
from fastapi.security import OAuth2PasswordBearer
from jose import JWTError, jwt

from database import SessionLocal, Usuario

SECRET_KEY = os.getenv("JWT_SECRET_KEY", "cambia-esta-clave-secreta-por-una-larga-y-aleatoria")
ALGORITHM = "HS256"
ACCESS_TOKEN_EXPIRE_MINUTES = int(os.getenv("ACCESS_TOKEN_EXPIRE_MINUTES", "60"))

oauth2_scheme = OAuth2PasswordBearer(tokenUrl="login")


def hash_password(password_plana: str) -> str:
    return bcrypt.hashpw(password_plana.encode("utf-8"), bcrypt.gensalt()).decode("utf-8")


def verificar_password(password_plana: str, password_hash: str) -> bool:
    if not password_plana or not password_hash:
        return False
    try:
        return bcrypt.checkpw(password_plana.encode("utf-8"), password_hash.encode("utf-8"))
    except ValueError:
        return False


def crear_token(data: dict, expires_delta: timedelta | None = None) -> str:
    to_encode = data.copy()
    expire = datetime.now(timezone.utc) + (
        expires_delta if expires_delta is not None else timedelta(minutes=ACCESS_TOKEN_EXPIRE_MINUTES)
    )
    to_encode.update({"exp": expire})
    return jwt.encode(to_encode, SECRET_KEY, algorithm=ALGORITHM)


def get_current_user(token: str = Depends(oauth2_scheme)) -> Usuario:
    credentials_exception = HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED,
        detail="Token inválido, expirado o ausente",
        headers={"WWW-Authenticate": "Bearer"},
    )
    try:
        payload = jwt.decode(token, SECRET_KEY, algorithms=[ALGORITHM])
        username: str | None = payload.get("sub")
        if not username:
            raise credentials_exception
    except JWTError:
        raise credentials_exception

    db = SessionLocal()
    try:
        user = db.query(Usuario).filter(Usuario.username == username).first()
    finally:
        db.close()

    if user is None:
        raise credentials_exception
    return user
