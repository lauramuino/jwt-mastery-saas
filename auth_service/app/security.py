import json
import uuid
from datetime import datetime, timedelta, timezone
import jwt
from jwt.algorithms import RSAAlgorithm
from cryptography.hazmat.primitives import serialization
from passlib.context import CryptContext
from .config import PRIVATE_KEY, PUBLIC_KEY, ALGORITHM, ACCESS_TOKEN_EXPIRE_MINUTES, REFRESH_TOKEN_EXPIRE_DAYS, ISSUER, AUDIENCE, KEY_ID

pwd_context = CryptContext(schemes=["bcrypt"], deprecated="auto")


def hash_password(password: str) -> str:
	return pwd_context.hash(password)

def verify_password(plain_password: str, hashed_password: str) -> bool:
	return pwd_context.verify(plain_password, hashed_password)

def create_access_token(data: dict) -> str:
    to_encode = data.copy()
    expire = datetime.now(timezone.utc) + timedelta(minutes=ACCESS_TOKEN_EXPIRE_MINUTES)
    to_encode.update({
        "exp": expire,
        "iss": ISSUER,
        "aud": AUDIENCE,
        "type": "access",
        "jti": str(uuid.uuid4())
    })
    return jwt.encode(to_encode, PRIVATE_KEY, algorithm=ALGORITHM)

def create_refresh_token(data: dict) -> str:
    to_encode = data.copy()
    expire = datetime.now(timezone.utc) + timedelta(days=REFRESH_TOKEN_EXPIRE_DAYS)
    to_encode.update({
        "exp": expire,
        "iss": ISSUER,
        "aud": "auth-service",
        "type": "refresh",
        "jti": str(uuid.uuid4())
    })
    return jwt.encode(to_encode, PRIVATE_KEY, algorithm=ALGORITHM)

def decode_token(token: str, expected_audience: str = "auth-service") -> dict:
    return jwt.decode(
        token,
        PUBLIC_KEY,
        algorithms=[ALGORITHM],
        issuer=ISSUER,
        audience=expected_audience
    )

def get_jwks() -> dict:
    public_key_obj = serialization.load_pem_public_key(PUBLIC_KEY.encode("utf-8"))
    jwk_dict = json.loads(RSAAlgorithm.to_jwk(public_key_obj))
    jwk_dict.update({
        "kid": KEY_ID,
        "use": "sig",
        "alg": ALGORITHM
    })
    return {"keys": [jwk_dict]}