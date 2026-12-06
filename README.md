# Product Review Management System

Software Engineering Activity Based Learning (PBL) project, II Year B.Tech I Sem,
CSE & CSE(AI), Vasireddy Venkatadri International Technological University (VVITU), 2026-27.

A web-based platform that manages products, customer reviews and ratings in one
place. Customers browse products and submit 1-5 star reviews, sellers manage
products and respond to feedback, moderators approve or reject reviews, and
administrators manage users, categories and reports. Average ratings are
calculated automatically from approved reviews.

**Supervisor:** Mr. B. Avinash, M.Tech (Ph.D), Assistant Professor

## Team

| Name | Registration No. |
|---|---|
| Kotyada Jayan Sai | 2025DICBT10117 |
| Kamanu Rohith Manikanta | 2025DICBT10094 |
| Kanugula Ayyappa | 2025DICBT10096 |
| Kurangi Sai | 2025DICBT10122 |

## Repository contents

| Path | What it is |
|---|---|
| `Product Review Management System.pdf` | Project report (PDF)
|`roduct Review Management System.pptx`.|presentation (PPT) 
|`API.md`|API reference 
| `prms/models.py` | Database models: User, Category, Product, Review |
| `prms/ratings.py` | Average rating calculation (Total Rating Points / Number of Reviews) |
| `prms/auth.py` | Token login and role-based access control |
| `prms/routes.py` | REST APIs for products, reviews, moderation, reports and users |
| `tests/test_app.py` | Automated tests for the report's test cases TC01-TC10 |
| `seed.py` | Creates demo accounts and sample products |

## Features (from the report's modules)

- Login and authentication with four roles: customer, seller, moderator, administrator
- Product and category management, with browse and search
- Review submission, editing, deletion and review history
- Automatic average rating, using approved reviews only
- Review moderation (approve or reject) and seller responses
- Review reports and user management for administrators

## Run locally

```bash
python -m venv .venv
source .venv/bin/activate        # Windows: .venv\Scripts\activate
pip install -r requirements.txt

python seed.py                   # optional demo data (password: password123)
python run.py                    # API at http://127.0.0.1:5000/api
pytest                           # run the tests
```

SQLite is used by default. To use MySQL as in the project plan, install
`PyMySQL` and set `DATABASE_URL`, for example
`mysql+pymysql://user:password@localhost/prms`.
Set `SECRET_KEY` to your own value before any real deployment.

## APIs

Full list with roles and examples: [docs/API.md](docs/API.md).

## Technology

Python, Flask, Flask-SQLAlchemy, SQLite (MySQL supported), pytest.
The report also plans an HTML/CSS/JavaScript and Bootstrap front end, which is
outside this snippet repository.

## Software engineering phases

Communication, Planning, Modeling, Construction, Testing and Deployment are
documented in the project report in `docs/`.
