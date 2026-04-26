from flask import Flask, render_template, request, redirect, url_for, session, flash
from flask_mysqldb import MySQL
from config import Config
from datetime import datetime
import random
import string
import uuid

app = Flask(__name__)
app.config.from_object(Config)

app.config['MYSQL_USER'] = Config.MYSQL_USER
app.config['MYSQL_PASSWORD'] = Config.MYSQL_PASSWORD
app.config['MYSQL_DB'] = Config.MYSQL_DATABASE
app.config['MYSQL_HOST'] = Config.MYSQL_HOST
app.config['MYSQL_CURSORCLASS'] = 'DictCursor'

mysql = MySQL(app)

# --- HELPERS ---
def generate_pnr():
    return ''.join(random.choices(string.ascii_uppercase + string.digits, k=6))

@app.route('/')
def index():
    cur = mysql.connection.cursor()
    # Fetch 5-6 flights for the live board
    cur.execute("SELECT flight_number, source, destination, departure_time, arrival_time FROM flights LIMIT 6")
    flights = cur.fetchall()
    cur.close()

    now = datetime.now()
    live_flights = []
    for f in flights:
        # Determine status based on time
        if f['departure_time'] < now < f['arrival_time']:
            f['status'] = "In Air"
            f['status_color'] = "warning"
        elif f['arrival_time'] < now:
            f['status'] = "Arrived"
            f['status_color'] = "secondary"
        else:
            f['status'] = "On Time"
            f['status_color'] = "success"
        live_flights.append(f)

    return render_template('index.html', live_flights=live_flights)

# --- USER AUTHENTICATION ---
@app.route('/register', methods=['GET', 'POST'])
def register():
    if request.method == 'POST':
        name, email, phone, password = request.form['name'], request.form['email'], request.form['phone'], request.form['password']
        cur = mysql.connection.cursor()
        try:
            cur.execute("INSERT INTO users (name, email, phone, password) VALUES (%s, %s, %s, %s)", 
                        (name, email, phone, password))
            mysql.connection.commit()
            flash("Registration Successful! Please Login.", "success")
            return redirect(url_for('login'))
        except:
            flash("Email already exists!", "danger")
        finally: cur.close()
    return render_template('register.html')

@app.route('/login', methods=['GET', 'POST'])
def login():
    if request.method == 'POST':
        email, password = request.form['email'], request.form['password']
        cur = mysql.connection.cursor()
        cur.execute("SELECT * FROM users WHERE email = %s AND password = %s", (email, password))
        user = cur.fetchone()
        cur.close()
        if user:
            session.update({'user_id': user['id'], 'user_name': user['name'], 'role': user['role']})
            flash(f"Welcome back, {user['name']}!", "success")
            if user['role'] == 'admin':
                return redirect(url_for('admin_dashboard'))
            return redirect(url_for('index'))
        flash("Invalid Email or Password", "danger")
    return render_template('login.html')

@app.route('/logout')
def logout():
    session.clear()
    flash("You have been logged out.", "info")
    return redirect(url_for('index'))

# --- FLIGHT SEARCH ---
@app.route('/search', methods=['GET'])
def search_flights():
    source, dest, date = request.args.get('source'), request.args.get('destination'), request.args.get('date')
    cur = mysql.connection.cursor()
    query = "SELECT * FROM flights WHERE source LIKE %s AND destination LIKE %s"
    params = (f"%{source}%", f"%{dest}%")
    if date:
        query += " AND DATE(departure_time) = %s"
        params += (date,)
    cur.execute(query, params)
    flights = cur.fetchall()
    cur.close()
    return render_template('search_results.html', flights=flights, source=source, dest=dest)

# --- SEAT SELECTION ---
@app.route('/book/seats/<int:flight_id>', methods=['GET', 'POST'])
def select_seats(flight_id):
    cur = mysql.connection.cursor()
    cur.execute("SELECT * FROM flights WHERE id = %s", (flight_id,))
    flight = cur.fetchone()
    cur.execute("SELECT * FROM seats WHERE flight_id = %s ORDER BY seat_number", (flight_id,))
    seats = cur.fetchall()
    cur.close()
    return render_template('seat_selection.html', flight=flight, seats=seats)

# --- PASSENGER DETAILS ---
@app.route('/book/passenger_details', methods=['POST'])
def passenger_details():
    if 'user_id' not in session:
        flash("Please login to continue booking", "warning")
        return redirect(url_for('login'))
    
    seat_ids_raw, flight_id = request.form.get('seat_ids'), request.form.get('flight_id')
    if not seat_ids_raw:
        flash("No seats selected!", "danger")
        return redirect(url_for('select_seats', flight_id=flight_id))
    
    seat_ids = seat_ids_raw.split(',')
    cur = mysql.connection.cursor()
    format_strings = ','.join(['%s'] * len(seat_ids))
    cur.execute(f"SELECT * FROM seats WHERE id IN ({format_strings})", tuple(seat_ids))
    selected_seats = cur.fetchall()
    cur.close()
    return render_template('passenger_details.html', seats=selected_seats, flight_id=flight_id)

# --- PAYMENT PROCESS ---
@app.route('/process_payment', methods=['POST'])
def process_payment():
    if 'user_id' not in session:
        return redirect(url_for('login'))
        
    flight_id = request.form.get('flight_id')
    seat_ids = request.form.getlist('seat_ids')
    p_names = request.form.getlist('p_name')
    p_ages = request.form.getlist('p_age')
    p_genders = request.form.getlist('p_gender')
    
    cur = mysql.connection.cursor()
    cur.execute("SELECT economy_price FROM flights WHERE id = %s", (flight_id,))
    flight = cur.fetchone()
    cur.close()
    
    total_amount = len(p_names) * float(flight['economy_price'])

    return render_template('payment.html', 
                           amount=total_amount, 
                           flight_id=flight_id, 
                           seat_ids=seat_ids,
                           p_names=p_names,
                           p_ages=p_ages,
                           p_genders=p_genders)

# --- CONFIRM BOOKING ---
@app.route('/confirm_booking', methods=['POST'])
def confirm_booking():
    user_id = session['user_id']
    flight_id = request.form.get('flight_id')
    amount = request.form.get('amount')
    seat_ids = request.form.getlist('seat_ids')
    p_names = request.form.getlist('p_name')
    p_ages = request.form.getlist('p_age')
    p_genders = request.form.getlist('p_gender')
    
    pnr = generate_pnr()
    trans_id = str(uuid.uuid4())[:12].upper()
    cur = mysql.connection.cursor()
    
    try:
        cur.execute("INSERT INTO bookings (user_id, flight_id, pnr, total_amount, status) VALUES (%s, %s, %s, %s, 'confirmed')", 
                    (user_id, flight_id, pnr, amount))
        booking_id = cur.lastrowid
        
        for i in range(len(p_names)):
            cur.execute("INSERT INTO passengers (booking_id, name, age, gender, seat_id) VALUES (%s, %s, %s, %s, %s)",
                        (booking_id, p_names[i], p_ages[i], p_genders[i], seat_ids[i]))
            cur.execute("UPDATE seats SET is_booked = 1, booking_id = %s WHERE id = %s", (booking_id, seat_ids[i]))
        
        cur.execute("INSERT INTO payments (booking_id, amount, transaction_id, status) VALUES (%s, %s, %s, 'Success')",
                    (booking_id, amount, trans_id))
            
        mysql.connection.commit()
        flash(f"Booking Successful! PNR: {pnr}", "success")
        return redirect(url_for('view_ticket', pnr=pnr))
    except Exception as e:
        mysql.connection.rollback()
        print(f"Error: {e}")
        flash("Booking failed.", "danger")
        return redirect(url_for('index'))
    finally: cur.close()

@app.route('/api/flight_status')
def flight_status():
    cur = mysql.connection.cursor()
    # Fetch flights departing today or soon
    cur.execute("SELECT flight_number, source, destination, departure_time, arrival_time FROM flights LIMIT 6")
    flights = cur.fetchall()
    cur.close()

    now = datetime.now()
    status_list = []

    for f in flights:
        # Simple logic to determine status
        if f['departure_time'] < now < f['arrival_time']:
            status = "In Air"
            color = "warning"
        elif f['arrival_time'] < now:
            status = "Arrived"
            color = "secondary"
        else:
            status = "On Time"
            color = "success"
        
        f['status'] = status
        f['status_color'] = color
        status_list.append(f)

    return render_template('includes/_flight_status_table.html', live_flights=status_list)

# --- ADMIN DASHBOARD ---
@app.route('/admin/dashboard')
def admin_dashboard():
    if session.get('role') != 'admin':
        flash("Unauthorized access!", "danger")
        return redirect(url_for('index'))
    
    cur = mysql.connection.cursor()
    
    # 1. Basic Stats
    cur.execute("SELECT COUNT(*) as total FROM bookings")
    stats = cur.fetchone()
    
    cur.execute("SELECT SUM(total_amount) as total_rev FROM bookings WHERE status = 'confirmed'")
    revenue_data = cur.fetchone()
    revenue = revenue_data['total_rev'] if revenue_data['total_rev'] else 0
    
    # 2. Flight List
    cur.execute("SELECT * FROM flights ORDER BY departure_time DESC")
    flights = cur.fetchall()
    
    # 3. NEW: Popular Routes (Group by destination)
    cur.execute("""
        SELECT destination, COUNT(*) as count 
        FROM bookings b 
        JOIN flights f ON b.flight_id = f.id 
        WHERE b.status = 'confirmed' 
        GROUP BY destination 
        ORDER BY count DESC LIMIT 5
    """)
    popular_routes = cur.fetchall()

    # 4. NEW: Recent Bookings
    cur.execute("""
        SELECT b.pnr, u.name as user_name, b.total_amount, b.status, b.booking_date 
        FROM bookings b 
        JOIN users u ON b.user_id = u.id 
        ORDER BY b.booking_date DESC LIMIT 5
    """)
    recent_bookings = cur.fetchall()
    
    cur.close()
    return render_template('admin_dashboard.html', 
                           flights=flights, 
                           stats=stats, 
                           revenue=revenue,
                           popular_routes=popular_routes,
                           recent_bookings=recent_bookings)

# --- ADMIN ADD FLIGHT ---
@app.route('/admin/add_flight', methods=['POST'])
def add_flight():
    if session.get('role') != 'admin': 
        return redirect(url_for('index'))
    
    economy_price = float(request.form.get('price'))
    business_price = economy_price * 2.5
    
    f_data = (
        request.form.get('f_num'), 
        request.form.get('airline'),
        request.form.get('source'), 
        request.form.get('dest'),
        request.form.get('dep_time'), 
        request.form.get('arr_time'),
        economy_price,
        business_price
    )
    
    cur = mysql.connection.cursor()
    try:
        # 1. Insert the Flight
        cur.execute("""INSERT INTO flights (flight_number, airline, source, destination, 
                       departure_time, arrival_time, economy_price, business_price, total_seats) 
                       VALUES (%s, %s, %s, %s, %s, %s, %s, %s, 60)""", f_data)
        
        # Get the ID of the flight we just created
        flight_id = cur.lastrowid
        
        # 2. AUTO-GENERATE SEATS (The Missing Piece)
        # We will create 5 rows (1-5) with 4 seats each (A, B, C, D)
        rows = range(1, 6)
        letters = ['A', 'B', 'C', 'D']
        
        for r in rows:
            for l in letters:
                seat_num = f"{r}{l}"
                # Determine category (e.g., Row 1 is Business, others are Economy)
                category = 'Business' if r == 1 else 'Economy'
                
                cur.execute("INSERT INTO seats (flight_id, seat_number, category, is_booked) VALUES (%s, %s, %s, 0)", 
                            (flight_id, seat_num, category))
        
        mysql.connection.commit()
        flash("Flight and 20 Seats initialized successfully!", "success")
        
    except Exception as e:
        mysql.connection.rollback()
        print(f"Database Error: {e}")
        flash("Error adding flight.", "danger")
    finally:
        cur.close()
    return redirect(url_for('admin_dashboard'))

# --- ADMIN: CANCEL/DELETE FLIGHT ---
@app.route('/admin/cancel_flight/<int:flight_id>', methods=['POST'])
def admin_cancel_flight(flight_id):
    if session.get('role') != 'admin': return redirect(url_for('index'))
    
    cur = mysql.connection.cursor()
    try:
        # 1. Update the flight status to 'Cancelled' (if you have a status column)
        # Or simply delete it (Note: This will delete associated seats if using CASCADE)
        cur.execute("DELETE FROM flights WHERE id = %s", (flight_id,))
        mysql.connection.commit()
        flash("Flight has been removed from the schedule.", "info")
    except Exception as e:
        mysql.connection.rollback()
        flash("Could not cancel flight. It might have active bookings.", "danger")
    finally:
        cur.close()
    return redirect(url_for('admin_dashboard'))

# --- ADMIN: EDIT FLIGHT ---
@app.route('/admin/edit_flight/<int:flight_id>', methods=['POST'])
def edit_flight(flight_id):
    if session.get('role') != 'admin': return redirect(url_for('index'))
    
    new_price = request.form.get('price')
    new_dep = request.form.get('dep_time')
    
    cur = mysql.connection.cursor()
    try:
        cur.execute("""UPDATE flights 
                       SET economy_price = %s, departure_time = %s 
                       WHERE id = %s""", (new_price, new_dep, flight_id))
        mysql.connection.commit()
        flash("Flight details updated successfully!", "success")
    except Exception as e:
        mysql.connection.rollback()
        flash("Update failed.", "danger")
    finally:
        cur.close()
    return redirect(url_for('admin_dashboard'))

# --- TICKET & BOOKINGS ---
@app.route('/ticket/<pnr>')
def view_ticket(pnr):
    cur = mysql.connection.cursor()
    cur.execute("""SELECT b.*, f.flight_number, f.airline, f.source, f.destination, f.departure_time 
                   FROM bookings b JOIN flights f ON b.flight_id = f.id WHERE b.pnr = %s""", (pnr,))
    booking = cur.fetchone()
    if not booking: return "Ticket Not Found", 404
    cur.execute("""SELECT p.*, s.seat_number FROM passengers p 
                   JOIN seats s ON p.seat_id = s.id WHERE p.booking_id = %s""", (booking['id'],))
    passengers = cur.fetchall()
    cur.close()
    return render_template('ticket.html', booking=booking, passengers=passengers)

@app.route('/my_bookings')
def my_bookings():
    if 'user_id' not in session: return redirect(url_for('login'))
    cur = mysql.connection.cursor()
    cur.execute("""SELECT b.*, f.flight_number, f.source, f.destination, f.departure_time 
                   FROM bookings b JOIN flights f ON b.flight_id = f.id 
                   WHERE b.user_id = %s ORDER BY b.booking_date DESC""", (session['user_id'],))
    bookings = cur.fetchall()
    cur.close()
    return render_template('my_bookings.html', bookings=bookings)

@app.route('/cancel_booking/<int:booking_id>', methods=['POST'])
def cancel_booking(booking_id):
    cur = mysql.connection.cursor()
    try:
        cur.execute("UPDATE bookings SET status = 'cancelled' WHERE id = %s", (booking_id,))
        cur.execute("UPDATE seats SET is_booked = 0, booking_id = NULL WHERE booking_id = %s", (booking_id,))
        mysql.connection.commit()
        flash("Booking cancelled.", "info")
    except:
        mysql.connection.rollback()
        flash("Failed.", "danger")
    finally: cur.close()
    return redirect(url_for('my_bookings'))

if __name__ == '__main__':
    app.run(debug=True)