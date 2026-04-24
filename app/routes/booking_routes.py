from flask import Blueprint, request, jsonify, render_template, redirect, url_for, flash
from flask_login import login_required, current_user
from app import db
from app.models.database import Slot, Booking, Vehicle, Payment, Notification, WaitingQueue
from datetime import datetime
import qrcode
import io
import base64

booking_bp = Blueprint('booking', __name__)

@booking_bp.route('/book-slot', methods=['GET', 'POST'])
@login_required
def book_slot():
    if request.method == 'POST':
        data = request.get_json() if request.is_json else request.form
        slot_id = data.get('slot_id')
        vehicle_id = data.get('vehicle_id')
        
        # Check if slot is available
        slot = Slot.query.get(slot_id)
        if not slot or slot.status != 'available':
            if request.is_json:
                return jsonify({'error': 'Slot not available'}), 400
            flash('Slot not available', 'danger')
            return redirect(url_for('user.slots_page'))
            
        # Check if vehicle exists and belongs to user
        vehicle = Vehicle.query.get(vehicle_id)
        if not vehicle or vehicle.user_id != current_user.id:
            if request.is_json:
                return jsonify({'error': 'Invalid vehicle'}), 400
            flash('Invalid vehicle', 'danger')
            return redirect(url_for('user.slots_page'))

        # Create booking
        booking = Booking(
            user_id=current_user.id,
            vehicle_id=vehicle_id,
            slot_id=slot_id,
            status='active'
        )
        slot.status = 'occupied'
        
        # Create notification
        notif = Notification(
            user_id=current_user.id,
            message=f"Booking confirmed for slot {slot.location}."
        )
        
        db.session.add(booking)
        db.session.add(notif)
        db.session.commit()
        
        if request.is_json:
            return jsonify({'message': 'Booking successful', 'booking_id': booking.id}), 201
            
        flash('Booking successful!', 'success')
        return redirect(url_for('user.dashboard'))
        
    slots = Slot.query.filter_by(status='available').all()
    vehicles = Vehicle.query.filter_by(user_id=current_user.id).all()
    return render_template('user/booking.html', slots=slots, vehicles=vehicles)

@booking_bp.route('/cancel-booking', methods=['POST'])
@login_required
def cancel_booking():
    data = request.get_json() if request.is_json else request.form
    booking_id = data.get('booking_id')
    
    booking = Booking.query.get(booking_id)
    if not booking or booking.user_id != current_user.id:
        return jsonify({'error': 'Booking not found'}), 404
        
    if booking.status != 'active':
        return jsonify({'error': 'Booking cannot be cancelled'}), 400
        
    booking.status = 'cancelled'
    booking.slot.status = 'available'
    
    # Check waiting queue
    next_in_queue = WaitingQueue.query.filter_by(status='waiting').order_by(WaitingQueue.timestamp.asc()).first()
    if next_in_queue:
        # Automatically assign to next person (simplified logic)
        next_in_queue.status = 'assigned'
        notif = Notification(
            user_id=next_in_queue.user_id,
            message=f"A slot has become available! Please proceed to book."
        )
        db.session.add(notif)
        
    db.session.commit()
    return jsonify({'message': 'Booking cancelled successfully'}), 200

@booking_bp.route('/join-queue', methods=['POST'])
@login_required
def join_queue():
    # Check if user is already in queue
    existing = WaitingQueue.query.filter_by(user_id=current_user.id, status='waiting').first()
    if existing:
        return jsonify({'message': 'Already in queue', 'queue_id': existing.id}), 200
        
    entry = WaitingQueue(user_id=current_user.id, status='waiting')
    db.session.add(entry)
    db.session.commit()
    return jsonify({'message': 'Joined queue successfully', 'queue_id': entry.id}), 201

@booking_bp.route('/queue-status')
@login_required
def queue_status():
    entry = WaitingQueue.query.filter_by(user_id=current_user.id).order_by(WaitingQueue.timestamp.desc()).first()
    if not entry:
        return jsonify({'status': 'not_in_queue'}), 404
        
    # Find position
    position = WaitingQueue.query.filter(
        WaitingQueue.status == 'waiting',
        WaitingQueue.timestamp < entry.timestamp
    ).count() + 1
    
    return jsonify({
        'status': entry.status,
        'position': position if entry.status == 'waiting' else 0
    })

@booking_bp.route('/generate-qr/<int:booking_id>')
@login_required
def generate_qr(booking_id):
    booking = Booking.query.get_or_404(booking_id)
    if booking.user_id != current_user.id:
        return "Unauthorized", 403
        
    qr_data = f"BookingID:{booking.id}|User:{current_user.name}|Slot:{booking.slot.location}"
    qr = qrcode.QRCode(version=1, box_size=10, border=5)
    qr.add_data(qr_data)
    qr.make(fit=True)
    
    img = qr.make_image(fill_color="cyan", back_color="black")
    buffered = io.BytesIO()
    img.save(buffered, format="PNG")
    img_str = base64.b64encode(buffered.getvalue()).decode()
    
    return jsonify({'qr_code': img_str})
