# Week 4 API Reference

Synchronized from FastAPI `/openapi.json` (`Modern Software Dev Starter (Week 4)`).

## Frontend
| Method | Path | Description | Status Codes |
|---|---|---|---|
| `GET` | `/` | Serves `week4/frontend/index.html` | `200` |

## Notes (`/notes`)
| Method | Path | Query / Body | Response Model | Status Codes |
|---|---|---|---|---|
| `GET` | `/notes/` | — | `list[NoteRead]` | `200` |
| `POST` | `/notes/` | `NoteCreate` (`title`: 1–200 non-blank chars, `content`: non-blank) | `NoteRead` | `201`, `422` |
| `GET` | `/notes/search/` | `?q=<string>` (optional, case-insensitive `ILIKE` on title & content) | `list[NoteRead]` | `200` |
| `GET` | `/notes/{note_id}` | — | `NoteRead` | `200`, `404` |
| `PUT` | `/notes/{note_id}` | `NoteUpdate` (optional non-blank `title`, `content`; at least one required) | `NoteRead` | `200`, `400`, `404`, `422` |
| `DELETE` | `/notes/{note_id}` | — | *(empty)* | `204`, `404` |
| `POST` | `/notes/{note_id}/extract` | — | `NoteExtractResponse` (`note_id`, `created_items`, `tags`) | `200`, `404` |

## Action Items (`/action-items`)
| Method | Path | Query / Body | Response Model | Status Codes |
|---|---|---|---|---|
| `GET` | `/action-items/` | — | `list[ActionItemRead]` | `200` |
| `POST` | `/action-items/` | `ActionItemCreate` (`description`: non-blank) | `ActionItemRead` | `201`, `422` |
| `PUT` | `/action-items/{item_id}/complete` | — | `ActionItemRead` (`completed: true`) | `200`, `404` |

## Schemas
- **`NoteRead`**: `{"id": int, "title": str, "content": str}`
- **`NoteCreate`**: `{"title": str, "content": str}`
- **`NoteUpdate`**: `{"title"?: str, "content"?: str}`
- **`ActionItemRead`**: `{"id": int, "description": str, "completed": bool}`
- **`ActionItemCreate`**: `{"description": str}`
- **`NoteExtractResponse`**: `{"note_id": int, "created_items": ActionItemRead[], "tags": str[]}`
