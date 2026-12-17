# Vehicle Service Management System

A clean, structured web application for managing **vehicle service records**, **maintenance tracking**, **service cost estimation**, **online service booking**, and **customer service information** using **Python (Flask + SQLite)**, **HTML**, **CSS**, and **JavaScript**.

## Features
- **Service Products & Protection Showcase:** Overview cards for Extended Warranty, Roadside Assistance (RSA Basic & RSA Plus plans), and an interactive Value-Added Car Care carousel.
- **Periodic Maintenance & Cost Calculator:** Standard replacement/inspection guides plus an interactive cost estimator calculating parts, labor, and optional add-on care charges.
- **Book A Service:** Online service booking flow that automatically creates/matches customer and vehicle records and adds a live job card to the workshop queue.
- **Workshop Operations & Records:** Real-time dashboard metrics, workflow progression (`Pending → In Progress → Completed → Delivered`), edit modal, print-ready receipt, odometer-aware maintenance tracking, and vehicle service history.

## Tech Stack
- **Backend:** Python 3, Flask, SQLite (`sqlite3`)
- **Frontend:** HTML5, CSS3, Vanilla JavaScript (`fetch` API)
- **Version Control:** Git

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
