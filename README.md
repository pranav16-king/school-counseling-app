# School Student Management / Career Counseling Platform

Tech stack:
- Python 3.10+
- Flask (app.py as entry point)
- MongoDB (Atlas or local)
- HTML + Tailwind CSS + Vanilla JS
- Chart.js for simple analytics visualization

## Quick Start

1) Create a virtual environment and install deps:
```bash
python -m venv .venv
. .venv/bin/activate  # Windows: .venv\Scripts\activate
pip install -r requirements.txt
```

2) Configure environment:
```bash
cp .env.sample .env
# edit .env with your values (MONGO_URI, SECRET_KEY, DB_NAME)
# If you have local MongoDB, MONGO_URI=mongodb://localhost:27017
```

3) Run the app:
```bash
flask --app app.py run --debug
```

4) Open http://127.0.0.1:5000/

## Default Roles
- student
- counselor
- admin

Create accounts via Signup page and choose a role.
