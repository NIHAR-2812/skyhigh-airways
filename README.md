# ✈️ SkyHigh Airways - Aeroplane Ticket Booking System

A premium, full-stack airline reservation system built with Flask and MySQL. This project features a modern UI/UX, an interactive airplane seat selection map, dynamic real-time flight boards, and secure database management.

![Python](https://img.shields.io/badge/Python-3.8+-blue.svg)
![Flask](https://img.shields.io/badge/Flask-Backend-green.svg)
![MySQL](https://img.shields.io/badge/MySQL-Database-orange.svg)
![Bootstrap](https://img.shields.io/badge/Bootstrap-5.3-purple.svg)

---

## 🌟 Key Features

### 👨‍💻 User Experience (Frontend)
* **Glassmorphism UI:** Premium, modern aesthetic with soft shadows, blurs, and an airline-inspired color palette.
* **Smart Search:** Dynamic dropdowns for route selection and time-aware date pickers (prevents booking past dates).
* **Live Flight Board:** Real-time departures and arrivals board with dynamic status badges (On Time, In Air, Departed).
* **Interactive Seat Map:** Visual 6-seat row layout with an aisle. Real-time visual feedback for Available (Green), Selected (Orange), and Occupied (Grey) seats.
* **E-Boarding Passes:** Printable digital tickets featuring dynamic passenger manifests and auto-generated QR codes.

### ⚙️ Backend & Database Security
* **Automated Seat Generation:** Uses MySQL **Triggers** to instantly generate 60 physical seats whenever a new flight is added to the database.
* **Role-Based Access Control:** Secure segregation between standard Passengers and Admins.
* **Cryptographic Hashing:** Passwords are fully hashed and salted before database storage.
* **Data Integrity:** Implements `ON DELETE CASCADE` across foreign keys to prevent orphaned passenger data.

---

## 🛠️ Technology Stack

* **Backend:** Python, Flask, Flask-MySQLdb
* **Database:** MySQL
* **Frontend:** HTML5, CSS3, Vanilla JavaScript
* **Styling Framework:** Bootstrap 5.3
* **Fonts & Icons:** Google Fonts (Inter), Unsplash API (Images), QRServer API (Tickets)

---

## 📂 Project Structure

```text
flight_booking_system/
│
├── app.py                  # Main Flask application and routing logic
├── skyhigh_db.sql          # Master database schema, triggers, and dummy data
│
├── static/
│   └── css/
│       └── style.css       # Custom global stylesheet (UI variables, animations)
│
└── templates/              # HTML Templates
    ├── base.html           # Main layout (Navbar, Footer, Alerts)
    ├── index.html          # Homepage & Flight Search
    ├── search_results.html # Flight listing cards
    ├── seat_selection.html # Interactive plane cabin UI
    ├── login.html          # User authentication
    ├── register.html       # User registration
    ├── my_bookings.html    # Passenger dashboard
    └── ticket.html         # Printable Boarding Pass
```

---

## 🚀 Installation & Setup Guide

### 1. Database Setup
1. Open MySQL Workbench (or XAMPP/WAMP).
2. Create a new SQL tab and paste the contents of `skyhigh_db.sql`.
3. Execute the script to create the database (`airline_db`), tables, triggers, and insert sample flights.

### 2. Python Environment Setup
Open your terminal and navigate to the project directory:
```bash
cd path/to/flight_booking_system
```

Create and activate a virtual environment:
* **Windows:**
  ```bash
  python -m venv venv
  venv\Scripts\activate
  ```
* **Mac/Linux:**
  ```bash
  python3 -m venv venv
  source venv/bin/activate
  ```

### 3. Install Dependencies
Install Flask and the MySQL connector:
```bash
pip install Flask Flask-MySQLdb Werkzeug
```
*(Note for Windows users: If `Flask-MySQLdb` fails due to C++ Build Tools, you can use `pip install pymysql` and update your app.py connection string).*

### 4. Run the Application
Start the Flask development server:
```bash
python app.py
```
The application will be live at: **`http://127.0.0.1:5000`**

---

## 🧪 Demo Credentials

To test the system immediately, you can use the pre-loaded dummy accounts (Check `skyhigh_db.sql` for exact passwords if you generated custom hashes):

* **Admin Account:** `admin@skyhigh.com` 
* **Test Passenger:** `john@example.com` 

---

## 👨‍🎓 Academic Project Details
This system was built to demonstrate proficiency in:
1. Relational Database Design (Entity-Relationship modeling).
2. Advanced SQL (Triggers, Stored Procedures, Foreign Key Constraints).
3. Web Application Architecture (MVC pattern using Flask).
4. Responsive UI/UX implementation.