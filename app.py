from flask import Flask, render_template, request, redirect, url_for, flash, session, jsonify
from flask_sqlalchemy import SQLAlchemy
from flask_bcrypt import Bcrypt
from config import Config
from datetime import datetime
import os
import qrcode
import io
import base64
import random

app = Flask(__name__)
app.config.from_object(Config)

db = SQLAlchemy(app)
bcrypt = Bcrypt(app)

# --- Database Models ---

class User(db.Model):
    __tablename__ = 'users'
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(100), nullable=False)
    email = db.Column(db.String(120), unique=True, nullable=False)
    password = db.Column(db.String(255), nullable=False)
    role = db.Column(db.String(20), default='user') # user, admin, security
    vehicles = db.relationship('Vehicle', backref='owner', lazy=True)
    bookings = db.relationship('Booking', backref='user', lazy=True)
    notifications = db.relationship('Notification', backref='user', lazy=True)

class Vehicle(db.Model):
    __tablename__ = 'vehicles'
    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey('users.id'))
    vehicle_number = db.Column(db.String(20), unique=True, nullable=False)
    type = db.Column(db.String(50))
    model = db.Column(db.String(100))
    fuel_type = db.Column(db.String(50))

class Slot(db.Model):
    __tablename__ = 'slots'
    id = db.Column(db.Integer, primary_key=True)
    slot_number = db.Column(db.String(20), unique=True, nullable=False)
    floor = db.Column(db.Integer, default=0)
    status = db.Column(db.String(20), default='available') # available, occupied, reserved

class Booking(db.Model):
    __tablename__ = 'bookings'
    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey('users.id'))
    slot_id = db.Column(db.Integer, db.ForeignKey('slots.id'))
    vehicle_id = db.Column(db.Integer, db.ForeignKey('vehicles.id'))
    booking_time = db.Column(db.DateTime, default=datetime.utcnow)
    exit_time = db.Column(db.DateTime, nullable=True)
    total_amount = db.Column(db.Float, default=0.0)
    status = db.Column(db.String(20), default='active') # active, completed, cancelled

    # Relationships
    slot = db.relationship('Slot', backref='bookings', lazy=True)
    vehicle = db.relationship('Vehicle', backref='bookings', lazy=True)

class Payment(db.Model):
    __tablename__ = 'payments'
    id = db.Column(db.Integer, primary_key=True)
    booking_id = db.Column(db.Integer, db.ForeignKey('bookings.id'))
    payment_method = db.Column(db.String(50))
    amount = db.Column(db.Float, nullable=False)
    status = db.Column(db.String(20), default='pending') # pending, paid
    transaction_id = db.Column(db.String(100), unique=True)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)

    # Relationship
    booking = db.relationship('Booking', backref='payment', uselist=False, lazy=True)

class Notification(db.Model):
    __tablename__ = 'notifications'
    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey('users.id'))
    message = db.Column(db.Text, nullable=False)
    is_read = db.Column(db.Boolean, default=False)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)

class Queue(db.Model):
    __tablename__ = 'queue'
    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey('users.id'))
    status = db.Column(db.String(20), default='waiting') # waiting, notified, cancelled
    created_at = db.Column(db.DateTime, default=datetime.utcnow)

# --- Routes & Logic ---

@app.route('/')
def index():
    return render_template('index.html')

@app.route('/about')
def about():
    return render_template('about.html')

@app.route('/contact')
def contact():
    return render_template('contact.html')

@app.route('/login', methods=['GET', 'POST'])
def login():
    if request.method == 'POST':
        email = request.form.get('email')
        password = request.form.get('password')
        user = User.query.filter_by(email=email).first()
        if user and bcrypt.check_password_hash(user.password, password):
            session['user_id'] = user.id
            session['user_name'] = user.name
            session['role'] = user.role
            flash('Login Successful!', 'success')
            return redirect(url_for('dashboard'))
        flash('Invalid Credentials', 'danger')
    return render_template('login.html')

@app.route('/register', methods=['GET', 'POST'])
def register():
    if request.method == 'POST':
        name = request.form.get('name')
        email = request.form.get('email')
        password = request.form.get('password')
        role = request.form.get('role', 'user')
        
        hashed_password = bcrypt.generate_password_hash(password).decode('utf-8')
        user = User(name=name, email=email, password=hashed_password, role=role)
        db.session.add(user)
        db.session.commit()
        flash('Registration Successful!', 'success')
        return redirect(url_for('login'))
    return render_template('register.html')

@app.route('/logout')
def logout():
    session.clear()
    return redirect(url_for('index'))

@app.route('/dashboard')
def dashboard():
    if 'user_id' not in session:
        return redirect(url_for('login'))
    
    user = User.query.get(session['user_id'])
    active_booking = Booking.query.filter_by(user_id=user.id, status='active').first()
    recent_notifications = Notification.query.filter_by(user_id=user.id).order_by(Notification.created_at.desc()).limit(5).all()
    
    return render_template('dashboard.html', user=user, active_booking=active_booking, notifications=recent_notifications)

@app.route('/slots')
def slots():
    if 'user_id' not in session:
        return redirect(url_for('login'))
    all_slots = Slot.query.order_by(Slot.floor, Slot.slot_number).all()
    return render_template('slots.html', slots=all_slots)

@app.route('/book/<int:slot_id>')
def book(slot_id):
    if 'user_id' not in session:
        return redirect(url_for('login'))
    
    slot = Slot.query.get_or_404(slot_id)
    if slot.status != 'available':
        flash('Slot is not available!', 'warning')
        return redirect(url_for('slots'))
    
    user_vehicles = Vehicle.query.filter_by(user_id=session['user_id']).all()
    return render_template('booking.html', slot=slot, vehicles=user_vehicles)

@app.route('/confirm-booking', methods=['POST'])
def confirm_booking():
    if 'user_id' not in session:
        return redirect(url_for('login'))
    
    slot_id = request.form.get('slot_id')
    vehicle_id = request.form.get('vehicle_id')
    
    slot = Slot.query.get(slot_id)
    if slot.status == 'available':
        booking = Booking(user_id=session['user_id'], slot_id=slot_id, vehicle_id=vehicle_id)
        slot.status = 'occupied'
        
        # Add notification
        notif = Notification(user_id=session['user_id'], message=f"Docking confirmed at {slot.slot_number}")
        
        db.session.add(booking)
        db.session.add(notif)
        db.session.commit()
        flash('Booking Confirmed!', 'success')
        return redirect(url_for('dashboard'))
    
    flash('Booking Failed', 'danger')
    return redirect(url_for('slots'))

@app.route('/payment/<int:booking_id>')
def payment(booking_id):
    if 'user_id' not in session:
        return redirect(url_for('login'))
    booking = Booking.query.get_or_404(booking_id)
    # Dynamic Pricing: Basic logic
    now = datetime.utcnow()
    duration = (now - booking.booking_time).total_seconds() / 3600
    amount = max(10, round(duration * 20, 2)) # Min 10, then 20/hr
    return render_template('payment.html', booking=booking, amount=amount)

@app.route('/process-payment', methods=['POST'])
def process_payment():
    booking_id = request.form.get('booking_id')
    amount = request.form.get('amount')
    method = request.form.get('method')
    
    booking = Booking.query.get(booking_id)
    payment = Payment(booking_id=booking_id, amount=amount, payment_method=method, status='paid', transaction_id=f"TXN-{random.randint(100000, 999999)}")
    
    booking.status = 'completed'
    booking.exit_time = datetime.utcnow()
    booking.total_amount = amount
    booking.slot.status = 'available'
    
    # Check queue if someone is waiting
    next_in_queue = Queue.query.filter_by(status='waiting').order_by(Queue.created_at).first()
    if next_in_queue:
        next_in_queue.status = 'notified'
        notif = Notification(user_id=next_in_queue.user_id, message="A slot has become available! Proceed to booking.")
        db.session.add(notif)

    db.session.add(payment)
    db.session.commit()
    return redirect(url_for('invoice', booking_id=booking_id))

@app.route('/invoice/<int:booking_id>')
def invoice(booking_id):
    booking = Booking.query.get_or_404(booking_id)
    payment = Payment.query.filter_by(booking_id=booking_id).first()
    return render_template('invoice.html', booking=booking, payment=payment)

@app.route('/history')
def history():
    if 'user_id' not in session:
        return redirect(url_for('login'))
    user_bookings = Booking.query.filter_by(user_id=session['user_id']).order_by(Booking.booking_time.desc()).all()
    return render_template('history.html', bookings=user_bookings)

@app.route('/vehicle', methods=['GET', 'POST'])
def vehicle():
    if 'user_id' not in session:
        return redirect(url_for('login'))
    if request.method == 'POST':
        v_num = request.form.get('vehicle_number')
        v_type = request.form.get('type')
        model = request.form.get('model')
        fuel = request.form.get('fuel_type')
        
        new_v = Vehicle(user_id=session['user_id'], vehicle_number=v_num, type=v_type, model=model, fuel_type=fuel)
        db.session.add(new_v)
        db.session.commit()
        flash('Vehicle Added!', 'success')
        return redirect(url_for('vehicle'))
    
    user_vehicles = Vehicle.query.filter_by(user_id=session['user_id']).all()
    return render_template('vehicle.html', vehicles=user_vehicles)

@app.route('/vehicle-health')
def vehicle_health():
    if 'user_id' not in session:
        return redirect(url_for('login'))
    user_vehicles = Vehicle.query.filter_by(user_id=session['user_id']).all()
    # Simulated health data
    health_data = []
    for v in user_vehicles:
        health_data.append({
            'vehicle': v,
            'battery': random.randint(70, 100),
            'tyre': random.randint(30, 35),
            'fuel': random.randint(20, 100)
        })
    return render_template('vehicle_health.html', health_data=health_data)

@app.route('/find-car')
def find_car():
    if 'user_id' not in session:
        return redirect(url_for('login'))
    active_booking = Booking.query.filter_by(user_id=session['user_id'], status='active').first()
    return render_template('find_car.html', booking=active_booking)

@app.route('/notifications')
def notifications():
    if 'user_id' not in session:
        return redirect(url_for('login'))
    user_notifs = Notification.query.filter_by(user_id=session['user_id']).order_by(Notification.created_at.desc()).all()
    # Mark as read
    for n in user_notifs:
        n.is_read = True
    db.session.commit()
    return render_template('notifications.html', notifications=user_notifs)

@app.route('/recommend')
def recommend():
    if 'user_id' not in session:
        return redirect(url_for('login'))
    # Recommendation logic: Find nearest available slot (simple: lowest floor/number)
    best_slot = Slot.query.filter_by(status='available').order_by(Slot.floor, Slot.slot_number).first()
    return render_template('recommend.html', slot=best_slot)

@app.route('/queue', methods=['GET', 'POST'])
def queue():
    if 'user_id' not in session:
        return redirect(url_for('login'))
    if request.method == 'POST':
        # Join queue
        existing = Queue.query.filter_by(user_id=session['user_id'], status='waiting').first()
        if not existing:
            new_q = Queue(user_id=session['user_id'])
            db.session.add(new_q)
            db.session.commit()
            flash('Joined waiting queue.', 'info')
        return redirect(url_for('queue'))
    
    user_q = Queue.query.filter_by(user_id=session['user_id']).order_by(Queue.created_at.desc()).first()
    position = 0
    if user_q and user_q.status == 'waiting':
        position = Queue.query.filter(Queue.status == 'waiting', Queue.created_at <= user_q.created_at).count()
        
    return render_template('queue.html', queue=user_q, position=position)

@app.route('/admin')
def admin():
    if session.get('role') != 'admin':
        return "Unauthorized", 403
    total_users = User.query.count()
    total_bookings = Booking.query.count()
    total_slots = Slot.query.count()
    occupied_slots = Slot.query.filter_by(status='occupied').count()
    return render_template('admin.html', users=total_users, bookings=total_bookings, slots=total_slots, occupied=occupied_slots)

@app.route('/analytics')
def analytics():
    if session.get('role') != 'admin':
        return "Unauthorized", 403
    return render_template('analytics.html')

@app.errorhandler(404)
def page_not_found(e):
    return render_template('404.html'), 404

if __name__ == '__main__':
    with app.app_context():
        db.create_all()
        # Seed initial slots if empty
        if Slot.query.count() == 0:
            for f in range(1, 4):
                for s in range(1, 11):
                    db.session.add(Slot(slot_number=f"{chr(64+f)}-{100+s}", floor=f, status='available'))
            db.session.commit()
    app.run(debug=True)
