# Research Education Hub — Telegram Bot

A modular, scalable Telegram bot built with **Python** and **python-telegram-bot v22** for medical students, health science students, researchers, and university learners.

## Architecture

```text
paulers-insight-bot/
├── main.py                  # Entry point, logging, lifecycle & polling
├── requirements.txt         # Minimal pinned dependencies
├── Procfile                 # Worker process declaration
├── .env.example             # Environment variable template
├── bot/
│   ├── config.py            # Env-var configuration (BOT_TOKEN, ADMIN_IDS, DB, PubMed)
│   ├── database.py          # SQLite (default) + PostgreSQL adapter, CRUD & analytics
│   ├── seed_data.py         # Idempotent seed catalog of legal open-access resources
│   ├── formatting.py        # Safe HTML escaping, cards, pagination & nav helpers
│   ├── services/
│   │   ├── pubmed.py        # Live NCBI PubMed E-utilities search (OA-first)
│   │   └── extensions.py    # Protocols for future AI assistant / summarizer / grants
│   └── handlers/
│       ├── menu.py          # /start, /help, Main Menu, About Us, Contact / Support
│       ├── resources.py     # Paginated category browser, topic roadmaps & detail cards
│       ├── articles.py      # Articles hub, databases directory & /pubmed live search
│       ├── search.py        # Unified /search across books, videos, articles & tools
│       ├── user.py          # /bookmarks, /daily subscription & background UTC scheduler
│       └── admin.py         # /admin dashboard (stats, add, edit, move, delete, broadcast)
└── tests/
    └── test_bot.py          # Automated unit & handler integration tests
```

## Features

- **Main Menu (`/start`)**: Interactive inline navigation for Books, Educational Videos, Research Articles, Research Tools, About Us, Contact / Support, Search, Bookmarks, and Daily Learning (plus Admin Dashboard for authorized IDs).
- **Books**: 4 categories (*Research Methodology, Biostatistics, Epidemiology, Data Analysis*) with full subtopic roadmaps and exclusively **legal, open-access** resources (WHO, CDC Stacks, OpenIntro, OpenStax, BMJ, Cochrane, R4DS, Python Data Science Handbook, Fundamentals of Data Visualization, Epidemiologist R Handbook).
- **Educational Videos**: 8 categories covering Methodology, Biostatistics, Epidemiology, Data Analysis, SPSS, R Programming, Scientific Writing, and Systematic Reviews & Meta-analysis.
- **Research Articles**: 8 categories, trusted database directory (PubMed, PMC, Google Scholar, DOAJ, Cochrane Library, WHO, ResearchGate), and **live PubMed search** (`/pubmed <topic>`) prioritizing free full-text articles with authors, publication year, abstract snippet, and PubMed/PMC links.
- **Research Tools**: 6 categories (Reference Management, Statistical Analysis, Literature Search, Systematic Review Tools, Research Writing & Plagiarism, Sample Size & Statistical Calculators) with official websites and beginner tutorials.
- **Search (`/search <keyword>`)**: Paginated search across titles, authors, descriptions, features, tags, and categories.
- **Bookmarks (`/bookmarks`)**: Save/remove any resource directly from its card.
- **Daily Research Learning (`/daily`)**: Optional daily micro-lesson across Methodology, Biostatistics, Epidemiology, and Data Analysis. Uses a restart-safe `daily_last_sent` tracker in the database.
- **Admin Dashboard (`/admin`)**: Strictly restricted to `ADMIN_IDS`. View stats, add new resources, edit fields, move categories, delete resources with confirmation, and trigger daily lesson delivery.

## Local Setup

1. Create a virtual environment and install dependencies:
   ```bash
   python -m venv .venv
   # Windows: .venv\Scripts\activate  |  Linux/macOS: source .venv/bin/activate
   pip install -r requirements.txt
   ```
2. Copy `.env.example` to `.env` and fill in your credentials:
   ```bash
   cp .env.example .env
   ```
   - Get `BOT_TOKEN` from `@BotFather`.
   - Find your numeric Telegram user ID (e.g., via `@userinfobot`) and set `ADMIN_IDS`.
3. Run tests:
   ```bash
   python -m unittest discover -s tests -v
   ```
4. Start the bot:
   ```bash
   python main.py
   ```

## Deployment Instructions

Set `BOT_TOKEN` and `ADMIN_IDS` (and optionally `SUPPORT_CONTACT`, `PUBMED_API_KEY`, `PUBMED_EMAIL`, `DATABASE_URL`) as **secret environment variables** in your hosting platform. Never commit `.env` or tokens to Git.

### AletCloud / PaaS Worker Deployment (Railway, Render, Fly.io, etc.)
- Deploy as a **Background Worker** (long polling does not expose an HTTP port).
- Start command: `python main.py` (declared in `Procfile`).
- Ensure outbound HTTPS access to `api.telegram.org` and `eutils.ncbi.nlm.nih.gov`.
- For persistent data across restarts/redeploys, attach a persistent volume for `data/research_bot.db` **or** configure PostgreSQL via `DATABASE_URL` and uncomment `psycopg[binary]` in `requirements.txt`.

### Security Note
If a bot token was ever committed to Git history previously, revoke/regenerate it immediately in `@BotFather` (`/revoke`) and update `BOT_TOKEN` in your hosting environment.

### Linux VPS (`systemd`)
```ini
[Unit]
Description=Research Education Hub Telegram Bot
After=network-online.target

[Service]
WorkingDirectory=/opt/paulers-insight-bot
EnvironmentFile=/opt/paulers-insight-bot/.env
ExecStart=/opt/paulers-insight-bot/.venv/bin/python main.py
Restart=always
RestartSec=5

[Install]
WantedBy=multi-user.target
```

## Scaling to PostgreSQL
1. Uncomment `psycopg[binary]>=3.2,<4.0` in `requirements.txt`.
2. Set `DATABASE_URL=postgresql://user:password@host:5432/dbname`.
3. Restart `python main.py` — schema creation and idempotent seeding run automatically.

## Future Extensions
`bot/services/extensions.py` defines protocols for plugging in:
- AI Research Assistant & proposal/questionnaire guidance
- AI article summarization for PubMed abstracts
- Statistical interpretation assistant
- Research opportunities, scholarships, and collaboration feeds
