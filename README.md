# Vehicle Service Management System

A clean, structured web application for managing **vehicle service records**, **maintenance tracking**, and **customer service information** using **Python (Flask + SQLite)**, **HTML**, **CSS**, and **JavaScript**.

## Features
- **Service Records & Workflow:** Create, search, filter, update, and delete vehicle service jobs across `Pending → In Progress → Completed → Delivered`.
- **Dashboard Summary:** Displays total customers, registered vehicles, active jobs, due/overdue maintenance count, revenue summary, and status breakdown bars.
- **Maintenance Tracking:** Tracks upcoming, due-soon, overdue, and completed maintenance schedules using both due dates and odometer readings.
- **Customer & Vehicle Directory:** Stores customer contact details, linked vehicles, live odometer updates, and per-vehicle service/maintenance history.
- **Printable Service Receipt:** Generates a clean print-ready summary view for any service job.

## Tech Stack
- **Backend:** Python 3, Flask, SQLite (`sqlite3`)
- **Frontend:** HTML5, CSS3, Vanilla JavaScript (`fetch` API)
- **Version Control:** Git

## Project Structure
```text
vehicle-service-management/
├── app.py               # Flask routes and REST API endpoints
├── db.py                # SQLite schema, sample seed data, and helper functions
├── requirements.txt     # Python dependency (Flask)
├── templates/
│   └── index.html       # Main web interface
├── static/
│   ├── styles.css       # Responsive styling and print receipt styles
│   └── app.js           # Client-side state, API integration, and modals
└── tests/
    └── test_app.py      # Automated unit tests using unittest
```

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
