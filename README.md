![Python](https://img.shields.io/badge/Python-3.11-blue)
![FastAPI](https://img.shields.io/badge/FastAPI-0.109-green)
![Next.js](https://img.shields.io/badge/Next.js-14-black)
![PostgreSQL](https://img.shields.io/badge/PostgreSQL-15-blue)
![Redis](https://img.shields.io/badge/Redis-7-red)
![Docker](https://img.shields.io/badge/Docker-Compose-blue)
![License](https://img.shields.io/badge/License-MIT-yellow)

# Feature Flag Manager

Production-ready feature flag management system with environment-based rules, percentage rollout, user allowlists, and comprehensive audit logging.

## Features

- **Environment-Based Flags**: Manage flags separately for `dev`, `staging`, and `prod` environments
- **Percentage Rollout**: Gradually roll out features from 0% to 100% of users
- **User Allowlists**: Enable features for specific users regardless of rollout percentage
- **Audit Logging**: Track who changed what and when
- **Redis Caching**: Fast flag retrieval with automatic cache invalidation
- **Frontend SDK**: React hook (`useFlags`) for easy flag consumption
- **Real-time Sync**: Polling-based flag updates in the frontend

## Tech Stack

| Layer | Technology |
|-------|------------|
| Backend | FastAPI (Python 3.11) |
| Database | PostgreSQL 15 |
| Cache | Redis 7 |
| Frontend | Next.js 14 (TypeScript) |
| Styling | Tailwind CSS |
| Containerization | Docker Compose |

## Quick Start

### Prerequisites

- Docker and Docker Compose
- Git

### Installation

1. Clone the repository:

```bash
git clone <repository-url>
cd feature-flag-manager
```

2. Copy the environment file:

```bash
cp .env.example .env
```

3. Start the application:

```bash
docker compose up --build
```

4. Access the application:
   - **Frontend**: http://localhost:3000
   - **API Documentation**: http://localhost:8000/docs
   - **API Health Check**: http://localhost:8000/health

## API Endpoints

| Method | Endpoint | Description |
|--------|----------|-------------|
| GET | `/flags` | List all flags |
| POST | `/flags` | Create a new flag |
| GET | `/flags/{key}` | Get a specific flag |
| DELETE | `/flags/{key}` | Delete a flag |
| PATCH | `/flags/{key}/rules` | Update flag rules for an environment |
| GET | `/flags/{key}/audit` | Get audit logs for a flag |
| GET | `/sdk/flags` | Get flags for SDK consumption |
| POST | `/sdk/flags/{key}/evaluate` | Evaluate a flag for a specific user |

## Data Model

### Flag

```json
{
  "id": 1,
  "key": "enable_dark_mode",
  "description": "Enable dark mode feature",
  "rules": [...],
  "created_at": "2024-01-01T00:00:00Z",
  "updated_at": "2024-01-01T00:00:00Z"
}
```

### FlagRule

```json
{
  "id": 1,
  "env": "prod",
  "enabled": true,
  "rollout_percent": 50,
  "allowlist": ["user_123", "user_456"]
}
```

### FlagAudit

```json
{
  "id": 1,
  "actor_id": "admin",
  "action": "update",
  "diff": {"changes": {"enabled": {"old": false, "new": true}}},
  "created_at": "2024-01-01T00:00:00Z"
}
```

## Frontend SDK Usage

### useFlags Hook

```tsx
import { useFlags } from '@/hooks/useFlags';

function MyComponent() {
  const { flags, isEnabled, isLoading } = useFlags({
    env: 'prod',
    userId: 'user_123',
    polling: true,
    pollingInterval: 10000,
  });

  if (isLoading) return <div>Loading...</div>;

  return (
    <div>
      {isEnabled('enable_dark_mode') ? (
        <DarkModeUI />
      ) : (
        <LightModeUI />
      )}
    </div>
  );
}
```

### useFlag Hook (Single Flag)

```tsx
import { useFlag } from '@/hooks/useFlags';

function FeatureComponent() {
  const { flag, isEnabled, isLoading } = useFlag('new_checkout', {
    env: 'prod',
    userId: 'user_123',
  });

  if (!isEnabled) return null;

  return <NewCheckoutFlow />;
}
```

## Flag Evaluation Logic

1. If the flag is **disabled**, return `false`
2. If the user is in the **allowlist**, return `true`
3. If rollout is **100%**, return `true`
4. If rollout is **0%**, return `false`
5. Otherwise, use **consistent hashing** to determine if the user is in the rollout percentage

## Development

### Running Tests

```bash
# Backend tests
cd api
pip install -r requirements.txt
pytest -v

# Frontend lint
cd web
npm install
npm run lint
```

### Local Development (without Docker)

**Backend:**

```bash
cd api
python -m venv venv
source venv/bin/activate
pip install -r requirements.txt
uvicorn main:app --reload
```

**Frontend:**

```bash
cd web
npm install
npm run dev
```

## Project Structure

```
feature-flag-manager/
├── api/                    # FastAPI backend
│   ├── main.py            # Application entry point
│   ├── models.py          # SQLAlchemy models
│   ├── schemas.py         # Pydantic schemas
│   ├── services.py        # Business logic
│   ├── cache.py           # Redis caching
│   ├── database.py        # Database configuration
│   ├── config.py          # App configuration
│   ├── requirements.txt   # Python dependencies
│   ├── Dockerfile         # API container
│   └── tests/             # API tests
├── web/                    # Next.js frontend
│   ├── src/
│   │   ├── app/           # Next.js app router
│   │   ├── components/    # React components
│   │   ├── hooks/         # Custom hooks (useFlags)
│   │   └── lib/           # API client
│   ├── package.json       # Node dependencies
│   └── Dockerfile         # Web container
├── compose.yml            # Docker Compose config
├── .env.example           # Environment template
└── README.md              # This file
```

## Environment Variables

| Variable | Description | Default |
|----------|-------------|---------|
| `POSTGRES_USER` | Database user | `postgres` |
| `POSTGRES_PASSWORD` | Database password | `postgres` |
| `POSTGRES_DB` | Database name | `feature_flags` |
| `DATABASE_URL` | Full database URL | Auto-generated |
| `REDIS_URL` | Redis connection URL | `redis://redis:6379/0` |
| `DB_PORT` | PostgreSQL exposed port | `5432` |
| `REDIS_PORT` | Redis exposed port | `6379` |
| `API_PORT` | API exposed port | `8000` |
| `WEB_PORT` | Frontend exposed port | `3000` |
| `NEXT_PUBLIC_API_URL` | API URL for frontend | `http://localhost:8000` |

> **Note:** If you have port conflicts, you can change the ports in `.env` file. For example, if port 5432 is already in use by another PostgreSQL instance, set `DB_PORT=5434` in your `.env` file.

## License

MIT License - feel free to use this project for your own purposes.
