from flask import Blueprint, request, jsonify, render_template, redirect, url_for, flash
from flask_login import login_required, current_user
from app import db
from app.models.database import Slot, Booking, User, Payment
from sqlalchemy import func

admin_bp = Blueprint('admin', __name__)

def admin_required(func):
    def wrapper(*args, **kwargs):
        if not current_user.is_authenticated or current_user.role != 'admin':
            return "Unauthorized", 403
        return func(*args, **kwargs)
    wrapper.__name__ = func.__name__
    return wrapper

@admin_bp.route('/admin/dashboard')
@login_required
@admin_required
def dashboard():
    total_users = User.query.count()
    total_slots = Slot.query.count()
    occupied_slots = Slot.query.filter_by(status='occupied').count()
    total_revenue = db.session.query(func.sum(Payment.amount)).scalar() or 0
    
    recent_bookings = Booking.query.order_by(Booking.entry_time.desc()).limit(10).all()
    
    return render_template('admin/dashboard.html', 
                           total_users=total_users, 
                           total_slots=total_slots, 
                           occupied_slots=occupied_slots, 
                           total_revenue=total_revenue,
                           recent_bookings=recent_bookings)

@admin_bp.route('/admin/analytics')
@login_required
@admin_required
def analytics():
    # Return data for charts
    return jsonify({
        'occupancy': Slot.query.filter_by(status='occupied').count(),
        'available': Slot.query.filter_by(status='available').count(),
        'total_revenue': db.session.query(func.sum(Payment.amount)).scalar() or 0
    })

@admin_bp.route('/admin/add-slot', methods=['POST'])
@login_required
@admin_required
def add_slot():
    data = request.get_json() if request.is_json else request.form
    location = data.get('location')
    
    slot = Slot(location=location, status='available')
    db.session.add(slot)
    db.session.commit()
    
    return jsonify({'message': 'Slot added successfully'}), 201

@admin_bp.route('/admin/remove-slot', methods=['DELETE'])
@login_required
@admin_required
def remove_slot():
    data = request.get_json()
    slot_id = data.get('slot_id')
    
    slot = Slot.query.get(slot_id)
    if slot:
        db.session.delete(slot)
        db.session.commit()
        return jsonify({'message': 'Slot removed successfully'}), 200
    return jsonify({'error': 'Slot not found'}), 404
