# Week 5 API Reference

Synchronized from FastAPI `/openapi.json` (`Modern Software Dev Starter (Week 5)`).

## Frontend
| Method | Path | Description | Status Codes |
|---|---|---|---|
| `GET` | `/` | Serves `week5/frontend/index.html` | `200` |

## Notes (`/notes`)
| Method | Path | Query / Body | Response Model | Status Codes |
|---|---|---|---|---|
| `GET` | `/notes/` | Optional `?tag=<name>` | `list[NoteRead]` | `200` |
| `POST` | `/notes/` | `NoteCreate` (`title`, `content`) | `NoteRead` | `201`, `422` |
| `GET` | `/notes/search/` | `?q=&page=1&page_size=10&sort=created_desc\|title_asc` | `PaginatedNotesRead` | `200`, `422` |
| `GET` | `/notes/{note_id}` | — | `NoteRead` | `200`, `404` |
| `PUT` | `/notes/{note_id}` | `NoteUpdate` (`title?`, `content?`) | `NoteRead` | `200`, `400`, `404`, `422` |
| `DELETE` | `/notes/{note_id}` | — | *(empty)* | `204`, `404` |
| `POST` | `/notes/{note_id}/tags` | `NoteTagAttach` (`tag_id?` or `name?`) | `NoteRead` | `200`, `400`, `404`, `422` |
| `DELETE` | `/notes/{note_id}/tags/{tag_id}` | — | `NoteRead` | `200`, `404` |
| `POST` | `/notes/{note_id}/extract` | `?apply=false\|true` | `NoteExtractResponse` | `200`, `404` |

## Action Items (`/action-items`)
| Method | Path | Query / Body | Response Model | Status Codes |
|---|---|---|---|---|
| `GET` | `/action-items/` | Optional `?completed=true\|false` | `list[ActionItemRead]` | `200` |
| `POST` | `/action-items/` | `ActionItemCreate` (`description`) | `ActionItemRead` | `201`, `422` |
| `POST` | `/action-items/bulk-complete` | `BulkCompleteRequest` (`ids: int[]`) | `BulkCompleteResponse` | `200`, `404`, `422` |
| `PUT` | `/action-items/{item_id}/complete` | — | `ActionItemRead` | `200`, `404` |

## Tags (`/tags`)
| Method | Path | Query / Body | Response Model | Status Codes |
|---|---|---|---|---|
| `GET` | `/tags/` | — | `list[TagRead]` | `200` |
| `POST` | `/tags/` | `TagCreate` (`name`) | `TagRead` | `201`, `409`, `422` |
| `DELETE` | `/tags/{tag_id}` | — | *(empty)* | `204`, `404` |
