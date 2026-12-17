# Vehicle Service Management System

A multi-page web application for managing **vehicle service records**, **maintenance tracking**, **service cost estimation**, **online service booking**, and **customer service information** using **Python (Flask + SQLite)**, **HTML**, **CSS**, and **JavaScript**.

## Pages & Routes
- `/` — **Home:** ProCARE service hero, quick product links, and live workshop summary.
- `/products` — **Service Products:** Extended & Anytime Warranty tabs, Roadside Assistance (RSA) plans, and Value-Added Car Care carousel.
- `/calculator` — **Cost Calculator:** Periodic maintenance guide and interactive cost estimator that passes estimates directly to `/book`.
- `/book` — **Book A Service:** Online appointment booking page that creates/matches customer & vehicle records and adds a live job card.
- `/workshop` — **Workshop Records:** Searchable job table, status workflow progression (`Pending → In Progress → Completed → Delivered`), edit modal, and printable receipts.
- `/maintenance` — **Maintenance Tracking:** Schedule tasks and monitor `Scheduled`, `Due Soon`, `Overdue`, and `Completed` items.
- `/customers` — **Customers & Vehicles:** Add customers, register vehicles, update odometer readings, and view per-vehicle service history.

## Project Structure
```text
vehicle-service-management/
├── config.py                # Brand name, contact info, hours, and footer text
├── app.py                   # Flask page routes and REST API endpoints
├── db.py                    # SQLite schema, sample data, and cost calculation helpers
├── requirements.txt         # Python dependency (Flask)
├── .gitignore               # Ignores local DB, __pycache__, and .venv files
├── .gitattributes           # Normalizes line endings across Windows/Linux
├── templates/
│   ├── base.html            # Shared navbar, dark/light toggle, modal, and footer
│   ├── home.html            # Home overview page (/)
│   ├── products.html        # Service products & car care (/products)
│   ├── calculator.html      # Maintenance guide & estimator (/calculator)
│   ├── book.html            # Online service booking (/book)
│   ├── workshop.html        # Service records & workflow (/workshop)
│   ├── maintenance.html     # Maintenance tracker (/maintenance)
│   └── customers.html       # Customers & vehicles directory (/customers)
├── static/
│   ├── styles.css           # Easy top-level font/color variables + responsive styles
│   └── app.js               # Page-specific DOM logic, theme toggle, and API calls
└── tests/
    └── test_app.py          # Automated unittest suite
```

## Quick Customization Guide
| What you want to change | File to edit | Notes |
| --- | --- | --- |
| **Fonts, font sizes, light/dark colors** | `static/styles.css` | Edit `--font-main`, `--font-size-body`, `--font-size-hero`, `--red`, `--navy` at the top of the file |
| **Brand name, helpline, email, hours** | `config.py` | Updates navbar, hero badge, and footer across all pages automatically |
| **Service pricing & starter sample data** | `db.py` | Edit `BASE_SERVICE_PRICES`, `VALUE_ADDED_CARE`, or `seed_sample_data()` |
| **Page layout or headings** | `templates/*.html` | Edit individual page templates or shared `templates/base.html` |
| **API routes & validation** | `app.py` | Edit REST endpoints (`/api/book-service`, `/api/services`, etc.) |

## Setup & Running Locally
```bash
pip install -r requirements.txt
python app.py
```
Then open `http://127.0.0.1:5000` in your browser.

## Running Tests
```bash
python -m unittest discover -s tests -v
```

## Version Control & Pushing to GitHub
The local repository is already initialized on `main` with `.gitignore` and `.gitattributes` configured so temporary databases and cache files are not committed.

To save future edits locally:
```bash
git status
git add .
git commit -m "Describe your change"
```

To publish to a new GitHub repository later:
```bash
git remote add origin https://github.com/<your-username>/<repo-name>.git
git push -u origin main
```
