# JWT Mastery: Enterprise Microservices Auth Architecture

A modular, multi-container authentication and authorization system built with **FastAPI**, **PostgreSQL**, **Redis**, and **Docker**. This capstone project implements production-grade JWT patterns from basic authentication to OpenID Connect (OIDC) style dynamic key discovery.

## System Architecture

```text
+-------------------+       1. Login (User/Pass)        +---------------------+

|                   | --------------------------------> |                     |
|   Client / User   | <-------------------------------- |    auth-service     |
|                   |   2. Access + Refresh JWT (RS256) |    (Port :8000)     |
+-------------------+                                   +---------------------+

         |                                                 |        |        ^
         | 3. GET /invoices                                |        |        |
         |    (Bearer Access Token)               PostgreSQL    Redis        |
         v                                         (Users)   (Blacklist)     |
+-------------------+                                                        |

|                   |   4. Fetch Public Key (Cached via PyJWKClient)         |
|  billing-service  | -------------------------------------------------------+
|   (Port :8001)    |        GET /.well-known/jwks.json
+-------------------+
```

### Key Security Features
* **Stateless RBAC:** Embeds user roles (`free`, `premium`, `admin`) inside signed JWT claims for zero-database-query route protection.
* **Two-Token Rotation:** Issues short-lived **Access Tokens** (15 min) alongside long-lived **Refresh Tokens** (7 days).
* **Instant Revocation:** Uses **Redis** with automatic TTL expiration to blacklist logged-out tokens across all microservices.
* **Asymmetric Signing (`RS256`) & JWKS Discovery:** `auth-service` signs tokens with a private key (`private.pem`) and exposes its public key via `/.well-known/jwks.json`. `billing-service` fetches and caches the public key over HTTP without sharing any local key files.
* **Strict Claim Validation:** Validates Key ID (`kid`), Issuer (`iss`), and Audience (`aud`) to prevent cross-service token replay attacks.

---

## Quick Start

### 1. Clone & Configure Environment
```bash
git clone <your-repo-url>
cd jwt-mastery-saas
cp .env.example .env
```

### 2. Generate RSA Key Pair
Run the helper script to generate `keys/private.pem` and `keys/public.pem` (kept out of Git via `.gitignore`):
```bash
chmod +x generate_keys.sh
./generate_keys.sh
```

### 3. Start the Containers
```bash
docker-compose up --build
```
* **Auth Service Swagger UI:** `http://localhost:8000/docs`
* **JWKS Public Key Endpoint:** `http://localhost:8000/.well-known/jwks.json`
* **Billing Service Swagger UI:** `http://localhost:8001/docs`

---

## API Endpoints

### Auth Service (`:8000`)

| Method | Endpoint | Access | Description |
| :--- | :--- | :--- | :--- |
| `GET` | `/.well-known/jwks.json` | Public | Exposes RSA public key in standard RFC 7517 JWK format. |
| `POST` | `/register` | Public | Create a user (`free`, `premium`, or `admin`). |
| `POST` | `/login` | Public | Returns an `access_token` and `refresh_token`. |
| `POST` | `/refresh` | Refresh Token | Exchanges a valid refresh token for a new access token. |
| `POST` | `/logout` | Bearer Token | Blacklists both access and refresh tokens in Redis. |
| `GET` | `/free-content` | Any Authenticated | Accessible by all valid users. |
| `GET` | `/premium-content` | `premium`, `admin` | Restricted by JWT `role` claim. |
| `DELETE` | `/admin/nuke` | `admin` | Restricted to admins only. |

### Billing Service (`:8001`)

| Method | Endpoint | Access | Description |
| :--- | :--- | :--- | :--- |
| `GET` | `/invoices` | Any Authenticated | Verifies JWT via JWKS (`iss` + `aud`) and returns invoices. |
| `POST` | `/refund/{id}` | `admin` | Enforces admin role independently without DB access. |
