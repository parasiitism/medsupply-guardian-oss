ADR 001: Use FastAPI for the backend API

Context
MedSupply Guardian requires a typed backend API for supply-chain analytics, agent tools, workflow execution,approval operations and health monitoring

The backend must support:
- request and response validation
- automatic OPENAPI documentation
- dependency injection
- testable route handlers
- application lifecycle management
- container and kubernetes deployment


Decision

Use the FastAPI as the HTTP API framework

The application will use:
- an application factory instead of module-level configuration process
- APIRouter modules for route organization
- Pydantic modoles for API contracts
- pydantic-settings for environment configuration
