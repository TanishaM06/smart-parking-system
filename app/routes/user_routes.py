from flask import Blueprint, render_template, jsonify
from flask_login import login_required, current_user
from app.models.database import Slot, Booking, Vehicle, Notification

user_bp = Blueprint('user', __name__)

@user_bp.route('/')
def home():
    return render_template('home.html')

@user_bp.route('/dashboard')
@login_required
def dashboard():
    return render_template('user/dashboard.html')

@user_bp.route('/slots')
@login_required
def slots_page():
    slots = Slot.query.all()
    return render_template('user/slots.html', slots=slots)

@user_bp.route('/recommendation')
@login_required
def recommendation():
    # Simple recommendation logic: find the first available slot
    recommended_slot = Slot.query.filter_by(status='available').first()
    return render_template('user/recommendation.html', slot=recommended_slot)

@user_bp.route('/history')
@login_required
def history():
    bookings = Booking.query.filter_by(user_id=current_user.id).order_by(Booking.entry_time.desc()).all()
    return render_template('user/history.html', bookings=bookings)

@user_bp.route('/notifications')
@login_required
def notifications():
    notifs = Notification.query.filter_by(user_id=current_user.id).order_by(Notification.timestamp.desc()).all()
    return render_template('user/notifications.html', notifications=notifs)
