from fastapi import Depends, HTTPException, status
from fastapi.security import OAuth2PasswordBearer
from jose import jwt, JWTError
import httpx

# Configuration Keycloak
KEYCLOAK_URL = "http://localhost:8080"
REALM = "awb"
CLIENT_ID = "awb-frontend"

# URL pour recuperer les cles publiques de Keycloak
CERTS_URL = f"{KEYCLOAK_URL}/realms/{REALM}/protocol/openid-connect/certs"
ISSUER = f"{KEYCLOAK_URL}/realms/{REALM}"

# Schema OAuth2 : indique d'ou vient le token
oauth2_scheme = OAuth2PasswordBearer(tokenUrl="token")

# Cache des cles publiques
_jwks_cache = None


async def get_jwks():
    """
    Recupere les cles publiques de Keycloak (pour verifier la signature des tokens).
    """
    global _jwks_cache
    if _jwks_cache is None:
        async with httpx.AsyncClient() as client:
            response = await client.get(CERTS_URL)
            _jwks_cache = response.json()
    return _jwks_cache


async def verifier_token(token: str = Depends(oauth2_scheme)) -> dict:
    try:
        jwks = await get_jwks()
        payload = jwt.decode(
            token,
            jwks,
            algorithms=["RS256"],
            issuer=ISSUER,
            options={"verify_aud": False}
        )
        return payload
    except Exception as e:
        print("=" * 60)
        print(f"ECHEC VERIFICATION TOKEN")
        print(f"Type   : {type(e).__name__}")
        print(f"Detail : {str(e)}")
        print("=" * 60)
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail=f"Token invalide : {str(e)}",
            headers={"WWW-Authenticate": "Bearer"}
        )
def extraire_roles(payload: dict) -> list:
    """
    Extrait la liste des roles depuis le payload du token.
    """
    return payload.get("realm_access", {}).get("roles", [])


def exiger_role(role_requis: str):
    """
    Cree une dependance FastAPI qui verifie que l'utilisateur a le role requis.
    Utilisation : Depends(exiger_role("admin"))
    """
    async def verificateur(payload: dict = Depends(verifier_token)) -> dict:
        roles = extraire_roles(payload)
        if role_requis not in roles:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail=f"Acces refuse : role '{role_requis}' requis"
            )
        return payload
    return verificateur