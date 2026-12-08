import os
import jwt
from jwt import PyJWKClient
import redis
from fastapi import HTTPException, Depends
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials

ALGORITHM = os.getenv("JWT_ALGORITHM")
ISSUER = "http://auth-service:8000"
EXPECTED_AUDIENCE = "billing-service"

JWKS_URL = os.getenv("JWKS_URL", "http://auth-service:8000/.well-known/jwks.json")
REDIS_URL = os.getenv("REDIS_URL", "redis://redis:6379/0")

# Fetches and caches public keys automatically from auth-service
jwks_client = PyJWKClient(JWKS_URL, cache_keys=True)
redis_client = redis.from_url(REDIS_URL, decode_responses=True)


security = HTTPBearer()


def verify_jwt(credentials: HTTPAuthorizationCredentials = Depends(security)) -> dict:
	token = credentials.credentials
	try:
		signing_key = jwks_client.get_signing_key_from_jwt(token)

		payload = jwt.decode(
            token,
            signing_key.key,
            algorithms=[ALGORITHM],
            issuer=ISSUER,
            audience=EXPECTED_AUDIENCE,
        )
		if payload.get("sub") is None or payload.get("type") != "access":
			raise HTTPException(status_code=401, detail="Invalid access token")

		if redis_client.exists(f"backlist:{payload.get('jti', '')}") == 1:
			raise HTTPException(status_code=401, detail="Token has been revoked")

		return payload
	except jwt.ExpiredSignatureError:
		raise HTTPException(status_code=401, detail="Token has expired")
	    except jwt.InvalidAudienceError:
        raise HTTPException(status_code=401, detail="Token not intended for billing-service")
    except jwt.InvalidIssuerError:
        raise HTTPException(status_code=401, detail="Untrusted token issuer")
    except jwt.PyJWKClientError:
        raise HTTPException(status_code=401, detail="Unable to verify signing key")
	except jwt.InvalidTokenError:
		raise HTTPException(status_code=401, detail="Invalid token signature")
