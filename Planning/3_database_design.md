# 3. Database design and normalisation

See `diagrams/erd.png` for the entity-relationship diagram.

## Tables

| Table | Key fields |
|---|---|
| `news_user` | id, username, email (unique), password (hashed), role |
| `news_publisher` | id, name (unique), description, created_at |
| `news_article` | id, title, content, author_id → user, publisher_id → publisher (nullable), approved, approved_by_id → user, approved_at, created_at, updated_at |
| `news_newsletter` | id, title, description, author_id → user, created_at |
| `news_approvedarticlelog` | id, article_id → article, title, source, received_at |
| `news_user_subscribed_publishers` | user_id, publisher_id (join table) |
| `news_user_subscribed_journalists` | from_user_id, to_user_id (join table) |
| `news_publisher_editors` | publisher_id, user_id (join table) |
| `news_publisher_journalists` | publisher_id, user_id (join table) |
| `news_newsletter_articles` | newsletter_id, article_id (join table) |
| `auth_group`, `auth_group_permissions`, `news_user_groups` | role groups and their permissions |

## How the design is normalised

- **First normal form (1NF):** every column holds a single value. There are no comma-separated lists. A reader's many subscriptions, a publisher's many staff and a newsletter's many articles each get their own join table, with one row per link.
- **Second normal form (2NF):** every table has a single-column primary key (`id`), so every other column depends on the whole key.
- **Third normal form (3NF):** no column depends on another non-key column. A publisher's name is stored only in `news_publisher`, and articles refer to it by `publisher_id`. Author details live only in `news_user`. The role is one column on the user, and permissions belong to groups rather than being copied onto each user.

`ApprovedArticleLog` deliberately keeps a copy of the title and source at the time of approval. It's a historical record of what was shared externally, so it should not change if the article is edited later.

## Integrity rules

- `publisher_id` is nullable. NULL means an independent article.
- An article's author must be a journalist who works for the chosen publisher (validated in the model and the API).
- Newsletters can only include approved articles.
- Deleting a publisher keeps its articles (`SET NULL`). Deleting a user removes their own articles and newsletters (`CASCADE`).
- The database is MariaDB, created and migrated with Django migrations (`news/migrations/0001_initial.py`).
