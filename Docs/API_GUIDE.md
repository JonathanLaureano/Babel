# Babel API Guide

## Base URL
`http://localhost:8000/api/`

## Authentication
Babel uses JWT Authentication.
- **Login**: `POST /api/users/login/`
  - Body: `{"username": "admin", "password": "password"}`
  - Response: `{"access": "token", "refresh": "token"}`
- **Headers**: `Authorization: Bearer <access_token>`

## Key Endpoints

### Translator
- `GET /translator/jobs/`: List all jobs.
- `POST /translator/jobs/`: Create a new job.
  ```json
  {
    "novel_url": "https://...",
    "chapters_requested": 5
  }
  ```
- `GET /translator/jobs/{id}/`: Get job details.
- `POST /translator/jobs/{id}/import_to_library/`: Import completed job.

### Library
- `GET /library/series/`: List all series.
- `GET /library/series/{id}/`: Get series details.
- `GET /library/series/{id}/chapters/`: Get chapters for a series.
- `GET /library/chapters/{id}/`: Get chapter content.

## Testing
Use `curl` or Postman to test endpoints.
```bash
curl -H "Authorization: Bearer <token>" http://localhost:8000/api/library/series/
```
