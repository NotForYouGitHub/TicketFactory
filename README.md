# TicketFactory

A management tool for software development. Tickets go in, their context is expanded, and agents apply the fix after verification and testing.

**Working now:** accounts, projects and a ticket board. **Next:** ticket analysis.

## Start it

You need [Python 3.12 or newer](https://www.python.org/downloads/) and [Node.js 22 or newer](https://nodejs.org/en/download). Then, in this folder:

```
python start.py
```

Open http://localhost:8001 and create an account. The first start downloads Django and TypeScript, so it needs the internet. Press Ctrl+C to stop. If another program already uses port 8001, change `PORT` in `start.py`.

| To do this | Run |
|---|---|
| Run the tests | `python start.py test` |
| Reset a forgotten password (Windows, email in small letters) | `.venv\Scripts\python backend\manage.py changepassword you@example.com` |

Accounts and tickets are kept in `backend/db.sqlite3`. Copy that file to back them up. Deleting it deletes everything.

## Where things are

| File | What it does |
|---|---|
| `start.py` | Installs what is needed, builds the front end and starts the server |
| `backend/tickets/models.py` | The database tables: User, Project, Ticket |
| `backend/tickets/forms.py` | Checks what people type before it is saved |
| `backend/tickets/views.py` | Answers each request from the page |
| `backend/tickets/middleware.py` | Refuses anyone who isn't logged in |
| `backend/tickets/tests.py` | The tests, including one account trying to open another's data |
| `backend/config/` | Settings and the list of addresses |
| `frontend/src/main.ts` | The screens |
| `frontend/src/api.ts` | Talks to the server |
| `frontend/src/dom.ts` | Helpers for building the page |
| `frontend/public/` | The page, its styles and fonts |

After changing a `.ts` file, restart `start.py`, or run `npm run watch` in `frontend` to rebuild on every save.

## Decisions

- **2026-12-27, Python and Django with SQLite:** Django has logins and password hashing built in, and SQLite is one file with nothing to install.
- **2026-12-27, TypeScript without a framework:** the only front end package is TypeScript itself, so there is little third-party code to trust.
- **2026-12-27, only an email and a password hash are stored about a person.** There is no admin site, because it would show one account's data to another.

## Before this goes online

It is built to run on one computer. The database file isn't encrypted, so anyone who can open your files can read the tickets. Going online also needs at least:

- HTTPS, with `SESSION_COOKIE_SECURE` and `CSRF_COOKIE_SECURE` turned on.
- Email confirmation. Until then, trying to sign up with an email shows whether it is already taken.
- A limit on sign-ups, and failed-login counts that survive a restart.
- A production web server instead of `runserver`.
- An independent security review and data protection advice.
