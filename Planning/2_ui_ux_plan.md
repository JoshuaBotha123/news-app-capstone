# 2. UI / UX plan

One shared layout (`base.html`) with a newspaper-style header. The navigation changes with the user's role, so each person only sees what they can use.

```
+----------------------------------------------------------------------+
| The Daily Byte        Articles  Publishers  Newsletters  [role links] |
+======================================================================+  <- red rule
| [messages]                                                           |
|                                                                      |
|   page content (cards grid / reading view / tables / forms)          |
|                                                                      |
+----------------------------------------------------------------------+
```

| Role | Extra navigation |
|---|---|
| Visitor | Log in, Register |
| Reader | My feed |
| Journalist | My work |
| Editor | Review queue |

## Pages

| Page | Who | Purpose |
|---|---|---|
| Latest news (`/`) | Everyone | Search plus a grid of approved article cards (publisher label, title, summary, author, date) |
| Article (`/articles/<id>/`) | Everyone (drafts: author and editors only) | Comfortable reading width, approval badge, Approve / Edit / Delete buttons by role |
| Publishers, publisher page | Everyone | Description, staff, articles, Subscribe button for readers |
| Journalist page | Everyone | Profile, articles, Subscribe button for readers |
| Newsletters, newsletter page | Everyone | Curated article lists; Edit / Delete for editors and the author |
| My feed | Readers | Articles from subscriptions, plus who they follow |
| My work | Journalists | Tables of their articles with Pending / Approved status, and their newsletters |
| Review queue | Editors | Pending articles with one-click Approve |
| Forms | Journalists, editors | Article and newsletter forms (publisher list limited to publishers the journalist works for) |
| Register / Log in | Visitors | Simple forms; role choice on register |

## UX decisions

- Status is always visible (Pending / Approved badges), so journalists know where their work stands.
- After every action a short message confirms what happened.
- Deleting asks for confirmation.
- Pages the user can't access show a friendly 403 page instead of a crash.
- The layout is responsive (CSS grid collapses on small screens).
