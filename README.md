# LESS — Less Effort, Smarter Systems

### Less work. More impact.

An AI-powered digital workplace platform designed
for small and medium-sized businesses.

LESS brings employee management, internal communication,
document management, time tracking and intelligent
workplace assistance into one unified application.

## Project Overview

LESS is an independent full-stack software project
focused on modern workplace digitalization.

The platform combines a Python backend, a relational
database, a responsive web interface and AI-powered
assistance.

## Core Features

| Module | Functionality |
|---|---|
| Authentication | JWT authentication and role-based access |
| People | Employee directory and profile search |
| Organization | Interactive organizational hierarchy |
| Communication | Private messaging and file sharing |
| Smart Inbox | AI summaries, priority and department classification |
| Time Tracking | Clock-in, clock-out, breaks and work history |
| Earnings | Estimated gross earnings and monthly overview |
| Documents | Personal and company document management |
| Lessie AI | Natural-language workplace assistance and navigation |
| HR Center | Employee document administration |
| Administration | User and role management |
| Personal Workspace | Personalized dashboard and theme settings |

## Meet Lessie

Lessie is an interactive AI workplace assistant.

Instead of only providing text-based answers, Lessie
is designed to guide users through the interface by
navigating to relevant pages and highlighting
specific interface elements.

Example requests:

- Where is the search button?
- Find an employee in the IT department.
- Show my monthly working hours.
- Where can I change my password?
- Find my employment contract.

## Technology Stack

### Frontend

- HTML5
- CSS3
- JavaScript (ES Modules)
- Responsive Design
- SVG and Web Animations API

### Backend

- Python
- FastAPI
- REST API
- Pydantic
- SQLite

### Artificial Intelligence

- Google Gemini API
- Structured AI responses
- Intent classification
- Permission-aware navigation

### Security and Testing

- JWT authentication
- Argon2 password hashing
- Role-based access control (RBAC)
- Parameterized SQL queries
- File and PDF validation
- Session invalidation
- Pytest
- Playwright

## System Architecture

```mermaid
flowchart TD
    U[User] --> F[Web Interface]
    F --> A[FastAPI REST API]
    A --> R[Authentication and RBAC]
    R --> S[Business Logic]
    S --> D[(SQLite Database)]
    S --> FS[File Storage]
    S --> AI[Gemini API]
    AI --> L[Lessie Navigation Engine]
    L --> F
```

## User Roles

- CEO
- Manager
- HR Manager
- IT Administrator
- Employee

Access to workplace resources is controlled
through role-based permissions.

## Design Philosophy

LESS uses a minimalist Liquid Glass-inspired interface
with translucent surfaces, ice-blue backgrounds,
burgundy accents and responsive layouts.

The interface supports light and dark themes.

## Development Goals

This project demonstrates practical experience in:

- Full-stack software development
- REST API design
- Relational database design
- Authentication and authorization
- AI integration
- Automated software testing
- UI and UX development
- Git version control

## Project Status

Final integration testing and deployment preparation.

LESS is a portfolio demonstration and is not intended
for production use without further security,
privacy and infrastructure reviews.

All demonstration employee records are fictional.

## Author

**Zülal Andac**

Computer Science Student
FH Dortmund, Germany

Independent Software Development Project

---

**LESS — Less work. More impact.**
