# LESS - Technical Architecture

## 1. Architecture Overview

LESS follows a modular full-stack architecture.

The frontend communicates with a FastAPI backend
through REST endpoints. Business logic, authorization
and data access are handled on the server.

## 2. Frontend Architecture

- Vanilla JavaScript with ES modules
- Modular page rendering
- Centralized API communication
- Hash-based navigation
- Reusable CSS components
- Light and dark themes
- Responsive layouts

## 3. Backend Architecture

- FastAPI route modules
- Pydantic request validation
- Service-layer business logic
- SQLite relational database
- Local file storage

## 4. Authentication and Authorization

Passwords are hashed using Argon2.

Authentication uses JWT access tokens.

Role-based access control determines which
resources and operations are available to each user.

Authorization is enforced on the backend,
not only through frontend visibility.

## 5. AI Integration

The Gemini API supports email analysis and
natural-language workplace assistance.

The AI assistant classifies user intent and
returns structured responses.

Application services handle authorized data
retrieval and navigation.

## 6. Lessie Navigation Engine

Lessie connects natural-language requests
with predefined interface targets.

Navigation targets are restricted to an allowlist.

The assistant can highlight interface elements
without automatically executing sensitive actions.

## 7. Data and File Security

The application uses parameterized SQL queries,
file validation and document access controls.

Personal documents are separated from
company-wide documents.

## 8. Testing Strategy

- Backend unit tests
- API integration tests
- Authorization tests
- File security tests
- AI response validation
- Navigation consistency tests
- Playwright browser tests

Final integration testing is in progress.

## 9. Current Limitations

- SQLite is used for the demonstration environment.
- AI availability depends on the external provider.
- Earnings are estimates, not payroll calculations.
- Customer emails use synthetic demonstration data.
- Production deployment requires additional
  infrastructure and security reviews.
- Public demo isolation must be verified before release.

