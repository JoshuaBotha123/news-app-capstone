# 1. Requirements

## Users and roles

| Role | Description |
|---|---|
| Visitor | Not logged in. Can read approved articles, publishers and newsletters. |
| Reader | Registered reader. Can view articles and newsletters, subscribe to publishers and journalists, and receive emails and an API feed of new articles from them. |
| Journalist | Writes articles independently or for publishers they belong to. Curates newsletters. |
| Editor | Works for publishers. Reviews, edits, deletes and approves articles. Edits and deletes newsletters. |
| Admin | Manages users, publishers and editor appointments in the Django admin. |

## Functional requirements

1. Users can register as a Reader or Journalist, and log in and out. Editors are created by an admin.
2. Each user has one role and is automatically added to the matching group (Readers, Journalists or Editors) with that group's permissions.
3. Reader-only fields (publisher and journalist subscriptions) are empty (`None`) for journalists and editors. Journalist-only data (independent articles and newsletters) is `None` for other roles.
4. Journalists can create, view, update and delete their own articles. An article is either independent or belongs to a publisher the journalist works for.
5. New articles start unapproved and are only visible to their author and editors.
6. Editors can see a review queue and approve articles. Only editors can approve.
7. When an article is approved:
   - every reader subscribed to its journalist or publisher is emailed the article,
   - the article is POSTed to the app's own `/api/approved/` endpoint and logged.
8. Readers can subscribe and unsubscribe from publishers and journalists, and see a personal feed.
9. Journalists can create newsletters (curated collections of approved articles). Editors can update and delete them. Everyone can view them.
10. A REST API provides token login, approved articles, subscribed articles, single-article CRUD by role, approval, newsletters and publishers.
11. Automated tests verify the API and website behave correctly for each role.

## Non-functional requirements

| Area | Requirement |
|---|---|
| Security | Passwords hashed; CSRF protection on forms; token authentication for the API; every view and endpoint checks role permissions; journalists can only change their own work; the internal `/api/approved/` endpoint needs a secret token; editors can't self-register. |
| Data integrity | Normalised MariaDB schema (3NF) with foreign keys; approval details stored with the article; newsletters may only contain approved articles. |
| Reliability | Email or API failures during approval are logged and never undo the approval. Notifications run only after the database save is committed, and only once per article. |
| Usability | Clear role-based navigation, status badges (Pending / Approved), confirmation before deleting, readable article layout, works on mobile. |
| Maintainability | PEP 8 code, modular files (models, roles, signals, services, API, views), docstrings and comments, 75 automated tests. |
| Portability | Settings from environment variables; runs with Docker Compose or local MariaDB; SQLite fallback for quick demos. |
| Performance | `select_related` and `prefetch_related` to avoid extra queries; approved-only filtering in the database. |
