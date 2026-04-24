from flask import Blueprint, request, jsonify, render_template, redirect, url_for, flash
from flask_login import login_required, current_user
from app import db
from app.models.database import Booking, Payment, Notification
from datetime import datetime

payment_bp = Blueprint('payment', __name__)

@payment_bp.route('/make-payment', methods=['GET', 'POST'])
@login_required
def make_payment():
    if request.method == 'POST':
        data = request.get_json() if request.is_json else request.form
        booking_id = data.get('booking_id')
        
        booking = Booking.query.get(booking_id)
        if not booking or booking.user_id != current_user.id:
            return jsonify({'error': 'Booking not found'}), 404
            
        # Calculate amount based on time
        # For simulation, use a fixed rate or dynamic pricing
        entry = booking.entry_time
        exit = datetime.utcnow()
        duration = (exit - entry).total_seconds() / 3600 # hours
        rate = 10 # base rate
        
        # Peak hours dynamic pricing (simplified)
        current_hour = datetime.utcnow().hour
        if 8 <= current_hour <= 10 or 17 <= current_hour <= 19:
            rate = 20 # Peak rate
            
        amount = max(rate, duration * rate)
        
        payment = Payment(
            booking_id=booking_id,
            amount=round(amount, 2),
            status='paid'
        )
        booking.status = 'completed'
        booking.exit_time = exit
        booking.slot.status = 'available'
        
        db.session.add(payment)
        db.session.commit()
        
        if request.is_json:
            return jsonify({'message': 'Payment successful', 'amount': amount}), 200
            
        flash(f'Payment of ${amount:.2f} successful!', 'success')
        return redirect(url_for('payment.invoice', payment_id=payment.id))
        
    active_bookings = Booking.query.filter_by(user_id=current_user.id, status='active').all()
    return render_template('payment/pay.html', bookings=active_bookings)

@payment_bp.route('/invoice/<int:payment_id>')
@login_required
def invoice(payment_id):
    payment = Payment.query.get_or_404(payment_id)
    if payment.booking.user_id != current_user.id:
        return "Unauthorized", 403
    return render_template('payment/invoice.html', payment=payment)
