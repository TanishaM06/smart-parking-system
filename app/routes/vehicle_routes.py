from flask import Blueprint, request, jsonify, render_template, redirect, url_for, flash
from flask_login import login_required, current_user
from app import db
from app.models.database import Vehicle, VehicleHealth
import random

vehicle_bp = Blueprint('vehicle', __name__)

@vehicle_bp.route('/add-vehicle', methods=['GET', 'POST'])
@login_required
def add_vehicle():
    if request.method == 'POST':
        data = request.get_json() if request.is_json else request.form
        v_number = data.get('vehicle_number')
        v_type = data.get('type')
        model = data.get('model')
        fuel = data.get('fuel_type')
        
        vehicle = Vehicle(
            user_id=current_user.id,
            vehicle_number=v_number,
            type=v_type,
            model=model,
            fuel_type=fuel
        )
        db.session.add(vehicle)
        db.session.flush() # Get vehicle ID
        
        # Initialize vehicle health with random data
        health = VehicleHealth(
            vehicle_id=vehicle.id,
            tyre="Good",
            battery="85%",
            fuel="60%",
            air_pressure="32 PSI",
            health_score=random.randint(70, 95)
        )
        db.session.add(health)
        db.session.commit()
        
        if request.is_json:
            return jsonify({'message': 'Vehicle added successfully'}), 201
            
        flash('Vehicle added successfully!', 'success')
        return redirect(url_for('user.dashboard'))
        
    return render_template('vehicle/add.html')

@vehicle_bp.route('/vehicle-health')
@login_required
def vehicle_health():
    vehicles = Vehicle.query.filter_by(user_id=current_user.id).all()
    return render_template('vehicle/health.html', vehicles=vehicles)
