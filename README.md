# The Daily Byte: Django news application

A news platform where **journalists** write articles (independently or for a **publisher**), **editors** review and approve them, and **readers** subscribe to the publishers and journalists they follow. When an article is approved, subscribers are emailed and the article is sent to the app's own REST API endpoint.

**Stack:** Django · Django REST Framework · MariaDB · Sphinx · Docker

## Features

- Custom user model with **Reader**, **Journalist** and **Editor** roles, each mapped to a permission group.
- Journalists write articles and newsletters. Editors review, edit, delete and approve.
- Readers subscribe to publishers and journalists and get a personal feed.
- On approval, a **Django signal**:
  - emails subscribers,
  - POSTs the article to `/api/approved/`.
- **REST API** with token authentication and role-based permissions.
- **75 automated tests.**
- **Sphinx documentation** in `docs/`.

---

## 1. Get your secrets (`.env`)

Passwords and keys are **not** stored in this repository. The app reads them from a `.env` file that you create yourself (it's listed in `.gitignore`).

```bash
cp .env.example .env          # Windows: copy .env.example .env
```

Open `.env` and replace every `change-me`:

| Setting | What to put |
|---|---|
| `DJANGO_SECRET_KEY` | Generate one: `python -c "import secrets; print(secrets.token_urlsafe(50))"` |
| `DB_PASSWORD` | A password you choose for the MariaDB `news_user` (use the same one when you create the user below) |
| `INTERNAL_API_TOKEN` | Any long random string (you can generate it the same way as the secret key) |

---

## 2. Run with a virtual environment (venv)

**Requirements:** Python 3.11+ and MariaDB 10.6+.

1. Create the database and user in MariaDB, using **your** password from `.env`:

   ```sql
   CREATE DATABASE news_db CHARACTER SET utf8mb4;
   CREATE USER 'news_user'@'localhost' IDENTIFIED BY 'your-db-password';
   GRANT ALL PRIVILEGES ON news_db.* TO 'news_user'@'localhost';
   GRANT ALL PRIVILEGES ON test_news_db.* TO 'news_user'@'localhost';  -- for tests
   FLUSH PRIVILEGES;
   ```

2. Set up and run the app:

   ```bash
   python -m venv venv
   venv\Scripts\activate             # Mac/Linux: source venv/bin/activate
   pip install -r requirements.txt
   python manage.py migrate
   python manage.py seed_demo        # optional demo data
   python manage.py runserver
   ```

3. Open http://127.0.0.1:8000

To try it **without MariaDB**, set `DB_ENGINE=sqlite` in `.env`.

---

## 3. Run with Docker

**Requirements:** Docker with Docker Compose. This also starts a MariaDB container, so you don't need to install MariaDB.

```bash
cp .env.example .env               # fill in your values (see step 1)
docker compose up --build
```

Open http://127.0.0.1:8000. Migrations and demo data run automatically. Stop it with `Ctrl + C`, or run `docker compose down`.

The app has also been tested in **GitHub Codespaces**. Open the repo in a codespace, then run the two commands above.

---

## Demo accounts

`python manage.py seed_demo` creates these accounts. The demo password is printed when the command runs.

| Username | Role |
|---|---|
| `reader1` | Reader |
| `journalist1`, `journalist2` | Journalists |
| `editor1` | Editor |

Emails are printed in the terminal (Django console email backend).

---

## Tests

```bash
python manage.py test news
```

## Documentation

The built HTML docs are committed so they're easy to read. Open `docs/_build/html/index.html` in a browser.

To rebuild them:

```bash
cd docs
make clean
make html                          # Windows: make.bat html
```

## REST API (summary)

Get a token, then send it with each request as `Authorization: Token <token>`:

```bash
curl -X POST -d "username=reader1&password=<password>" http://127.0.0.1:8000/api/token/
```

| Method | Endpoint | Who |
|---|---|---|
| GET | `/api/articles/` | Everyone: approved articles |
| GET | `/api/articles/subscribed/` | Readers |
| GET | `/api/articles/<id>/` | Everyone |
| POST | `/api/articles/` | Journalists |
| PUT / DELETE | `/api/articles/<id>/` | Editors, or the author |
| POST | `/api/articles/<id>/approve/` | Editors |
| GET / POST | `/api/newsletters/` | View: everyone. Create: journalists |
| GET | `/api/publishers/` | Everyone |

See `docs/` and the `Planning/` folder for the full design.

## Git workflow used

- `main`: the working application.
- `docs`: docstrings added one script per commit, then the generated Sphinx docs.
- `container`: Dockerfile, docker-compose and `.dockerignore`.

Both branches were merged into `main`.
