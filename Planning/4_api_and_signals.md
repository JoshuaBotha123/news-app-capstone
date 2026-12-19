# 4. API and approval design

## Serialisation

DRF `ModelSerializer`s for **Article**, **User**, **Newsletter** and **Publisher** (plus the approval log). JSON is used because it's compact and maps directly onto Python and JavaScript objects.

- `author`, `approved`, `approved_by` and `approved_at` are read-only, so a journalist can't post an article as someone else or approve their own work.
- `UserSerializer` returns `None` for reader-only fields when the user isn't a reader.

## Endpoints

Resources use plural nouns and HTTP methods for actions. Actions that aren't plain CRUD are extra routes on the resource: `subscribed`, `pending`, `approve`.

| Method | Endpoint | Reader | Journalist | Editor |
|---|---|---|---|---|
| GET | /api/articles/ | ✅ | ✅ | ✅ |
| GET | /api/articles/subscribed/ | ✅ | ❌ 403 | ❌ 403 |
| GET | /api/articles/{id}/ | ✅ approved | ✅ approved + own | ✅ all |
| POST | /api/articles/ | ❌ 403 | ✅ | ❌ 403 |
| PUT/PATCH | /api/articles/{id}/ | ❌ 403 | own only | ✅ |
| DELETE | /api/articles/{id}/ | ❌ 403 | own only | ✅ |
| POST | /api/articles/{id}/approve/ | ❌ 403 | ❌ 403 | ✅ |
| GET | /api/articles/pending/ | ❌ | ❌ | ✅ |
| GET/POST | /api/newsletters/ | view | view, create | view |
| PUT/DELETE | /api/newsletters/{id}/ | ❌ | own only | ✅ |
| GET | /api/publishers/ | ✅ | ✅ | ✅ |

**Authentication:** DRF token authentication. `POST /api/token/` with username and password returns a token, which is sent as `Authorization: Token <token>`.

## Approval: Option 1, Django signals

1. An editor approves (website button or `POST /api/articles/{id}/approve/`), and `article.approve(editor)` saves the article.
2. A `pre_save` signal remembers whether it was already approved.
3. A `post_save` signal sees the change from unapproved to approved, and after the transaction commits:
   - `email_subscribers()` emails every reader subscribed to the journalist or publisher,
   - `post_approved_article()` uses `requests.post` to send `{article_id, title, source}` to `/api/approved/` with an internal token header,
   - `/api/approved/` checks the token and stores an `ApprovedArticleLog` row.
4. Failures (mail server or API down) are logged and don't undo the approval. Editing an already-approved article doesn't notify again.

See `diagrams/sequence_approval.png` and `diagrams/sequence_api.png`.
