"""
Hospital Management System - Main Application
"""
from flask import Flask, render_template, redirect, url_for, request, flash, session
from flask_login import LoginManager, login_user, logout_user, login_required, current_user
from werkzeug.security import generate_password_hash, check_password_hash
from datetime import datetime, date, time, timedelta
from database import db, User, Patient, Doctor, DoctorAvailability, Appointment, MedicalRecord, Bill, init_db
import os

app = Flask(__name__)
app.config['SECRET_KEY'] = 'hms-secret-key-2024'
app.config['SQLALCHEMY_DATABASE_URI'] = 'sqlite:///hms.db'
app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False

# Initialize database
init_db(app)

# Setup Flask-Login
login_manager = LoginManager()
login_manager.init_app(app)
login_manager.login_view = 'login'

@login_manager.user_loader
def load_user(user_id):
    return User.query.get(int(user_id))

# ==================== ROUTES ====================

# Home route
@app.route('/')
def index():
    if current_user.is_authenticated:
        return redirect(url_for('dashboard'))
    return render_template('index.html')

# Authentication routes
@app.route('/login', methods=['GET', 'POST'])
def login():
    if current_user.is_authenticated:
        return redirect(url_for('dashboard'))
    
    if request.method == 'POST':
        username = request.form.get('username')
        password = request.form.get('password')
        
        user = User.query.filter_by(username=username).first()
        
        if user and check_password_hash(user.password_hash, password):
            login_user(user)
            flash('Login successful!', 'success')
            next_page = request.args.get('next')
            return redirect(next_page if next_page else url_for('dashboard'))
        else:
            flash('Invalid username or password', 'danger')
    
    return render_template('login.html')

@app.route('/register', methods=['GET', 'POST'])
def register():
    if current_user.is_authenticated:
        return redirect(url_for('dashboard'))
    
    if request.method == 'POST':
        username = request.form.get('username')
        email = request.form.get('email')
        password = request.form.get('password')
        confirm_password = request.form.get('confirm_password')
        role = request.form.get('role')
        
        if password != confirm_password:
            flash('Passwords do not match', 'danger')
            return render_template('register.html')
        
        if User.query.filter_by(username=username).first():
            flash('Username already exists', 'danger')
            return render_template('register.html')
        
        if User.query.filter_by(email=email).first():
            flash('Email already exists', 'danger')
            return render_template('register.html')
        
        # Create user
        user = User(
            username=username,
            email=email,
            password_hash=generate_password_hash(password),
            role=role
        )
        db.session.add(user)
        db.session.commit()
        
        # Create profile based on role
        if role == 'patient':
            patient_id = Patient.generate_patient_id()
            patient = Patient(
                user_id=user.id,
                patient_id=patient_id,
                first_name=request.form.get('first_name'),
                last_name=request.form.get('last_name'),
                date_of_birth=datetime.strptime(request.form.get('date_of_birth'), '%Y-%m-%d').date(),
                gender=request.form.get('gender'),
                phone=request.form.get('phone'),
                email=email,
                address=request.form.get('address')
            )
            db.session.add(patient)
        
        elif role == 'doctor':
            doctor_id = Doctor.generate_doctor_id()
            doctor = Doctor(
                user_id=user.id,
                doctor_id=doctor_id,
                first_name=request.form.get('first_name'),
                last_name=request.form.get('last_name'),
                specialization=request.form.get('specialization'),
                qualification=request.form.get('qualification'),
                experience=request.form.get('experience'),
                phone=request.form.get('phone'),
                email=email
            )
            db.session.add(doctor)
        
        db.session.commit()
        flash('Registration successful! Please login.', 'success')
        return redirect(url_for('login'))
    
    return render_template('register.html')

@app.route('/logout')
@login_required
def logout():
    logout_user()
    flash('You have been logged out', 'info')
    return redirect(url_for('login'))

# Dashboard route
@app.route('/dashboard')
@login_required
def dashboard():
    if current_user.role == 'patient':
        patient = Patient.query.filter_by(user_id=current_user.id).first()
        appointments = Appointment.query.filter_by(patient_id=patient.id).order_by(Appointment.appointment_date.desc()).all() if patient else []
        bills = Bill.query.filter_by(patient_id=patient.id).order_by(Bill.created_at.desc()).all() if patient else []
        return render_template('patient/dashboard.html', patient=patient, appointments=appointments, bills=bills)
    
    elif current_user.role == 'doctor':
        doctor = Doctor.query.filter_by(user_id=current_user.id).first()
        appointments = Appointment.query.filter_by(doctor_id=doctor.id).order_by(Appointment.appointment_date.desc()).all() if doctor else []
        return render_template('doctor/dashboard.html', doctor=doctor, appointments=appointments)
    
    elif current_user.role == 'admin':
        patients = Patient.query.all()
        doctors = Doctor.query.all()
        appointments = Appointment.query.order_by(Appointment.appointment_date.desc()).limit(10).all()
        bills = Bill.query.order_by(Bill.created_at.desc()).limit(10).all()
        return render_template('admin/dashboard.html', patients=patients, doctors=doctors, appointments=appointments, bills=bills)
    
    return redirect(url_for('login'))

# ==================== PATIENT ROUTES ====================

@app.route('/doctors')
@login_required
def doctors():
    if current_user.role != 'patient':
        flash('Access denied', 'danger')
        return redirect(url_for('dashboard'))
    
    all_doctors = Doctor.query.filter_by(is_available=True).all()
    return render_template('patient/doctors.html', doctors=all_doctors)

@app.route('/book-appointment/<int:doctor_id>', methods=['GET', 'POST'])
@login_required
def book_appointment(doctor_id):
    if current_user.role != 'patient':
        flash('Access denied', 'danger')
        return redirect(url_for('dashboard'))
    
    doctor = Doctor.query.get_or_404(doctor_id)
    patient = Patient.query.filter_by(user_id=current_user.id).first()
    
    if request.method == 'POST':
        appointment_date = datetime.strptime(request.form.get('appointment_date'), '%Y-%m-%d').date()
        appointment_time = datetime.strptime(request.form.get('appointment_time'), '%H:%M').time()
        reason = request.form.get('reason')
        
        appointment = Appointment(
            appointment_id=Appointment.generate_appointment_id(),
            patient_id=patient.id,
            doctor_id=doctor.id,
            appointment_date=appointment_date,
            appointment_time=appointment_time,
            reason=reason,
            status='scheduled'
        )
        db.session.add(appointment)
        db.session.commit()
        
        flash('Appointment booked successfully!', 'success')
        return redirect(url_for('dashboard'))
    
    # Get available dates (next 30 days)
    available_dates = []
    today = date.today()
    for i in range(1, 31):
        available_dates.append(today + timedelta(days=i))
    
    return render_template('patient/book_appointment.html', doctor=doctor, available_dates=available_dates)

@app.route('/my-appointments')
@login_required
def my_appointments():
    if current_user.role != 'patient':
        flash('Access denied', 'danger')
        return redirect(url_for('dashboard'))
    
    patient = Patient.query.filter_by(user_id=current_user.id).first()
    appointments = Appointment.query.filter_by(patient_id=patient.id).order_by(Appointment.appointment_date.desc()).all() if patient else []
    return render_template('patient/appointments.html', appointments=appointments)

@app.route('/cancel-appointment/<int:appointment_id>')
@login_required
def cancel_appointment(appointment_id):
    if current_user.role != 'patient':
        flash('Access denied', 'danger')
        return redirect(url_for('dashboard'))
    
    patient = Patient.query.filter_by(user_id=current_user.id).first()
    appointment = Appointment.query.get_or_404(appointment_id)
    
    if appointment.patient_id != patient.id:
        flash('Access denied', 'danger')
        return redirect(url_for('dashboard'))
    
    appointment.status = 'cancelled'
    db.session.commit()
    flash('Appointment cancelled successfully', 'success')
    return redirect(url_for('my_appointments'))

# ==================== DOCTOR ROUTES ====================

@app.route('/doctor/patients')
@login_required
def doctor_patients():
    if current_user.role != 'doctor':
        flash('Access denied', 'danger')
        return redirect(url_for('dashboard'))
    
    doctor = Doctor.query.filter_by(user_id=current_user.id).first()
    appointments = Appointment.query.filter_by(doctor_id=doctor.id).all()
    patient_ids = set(appt.patient_id for appt in appointments)
    patients = Patient.query.filter(Patient.id.in_(patient_ids)).all() if patient_ids else []
    
    return render_template('doctor/patients.html', patients=patients)

@app.route('/doctor/appointments')
@login_required
def doctor_appointments():
    if current_user.role != 'doctor':
        flash('Access denied', 'danger')
        return redirect(url_for('dashboard'))
    
    doctor = Doctor.query.filter_by(user_id=current_user.id).first()
    appointments = Appointment.query.filter_by(doctor_id=doctor.id).order_by(Appointment.appointment_date.desc()).all() if doctor else []
    return render_template('doctor/appointments.html', appointments=appointments)

@app.route('/doctor/update-appointment/<int:appointment_id>', methods=['POST'])
@login_required
def doctor_update_appointment(appointment_id):
    if current_user.role != 'doctor':
        flash('Access denied', 'danger')
        return redirect(url_for('dashboard'))
    
    appointment = Appointment.query.get_or_404(appointment_id)
    appointment.status = request.form.get('status')
    db.session.commit()
    
    flash('Appointment updated successfully', 'success')
    return redirect(url_for('doctor_appointments'))

@app.route('/medical-records/add/<int:patient_id>', methods=['GET', 'POST'])
@login_required
def add_medical_record(patient_id):
    if current_user.role != 'doctor':
        flash('Access denied', 'danger')
        return redirect(url_for('dashboard'))
    
    doctor = Doctor.query.filter_by(user_id=current_user.id).first()
    patient = Patient.query.get_or_404(patient_id)
    
    if request.method == 'POST':
        # Check if doctor has an appointment with this patient
        appointment_id = request.form.get('appointment_id')
        
        record = MedicalRecord(
            record_id=MedicalRecord.generate_record_id(),
            patient_id=patient.id,
            doctor_id=doctor.id,
            appointment_id=appointment_id if appointment_id else None,
            diagnosis=request.form.get('diagnosis'),
            symptoms=request.form.get('symptoms'),
            prescription=request.form.get('prescription'),
            treatment=request.form.get('treatment'),
            notes=request.form.get('notes')
        )
        db.session.add(record)
        db.session.commit()
        
        flash('Medical record added successfully', 'success')
        return redirect(url_for('doctor_patients'))
    
    appointments = Appointment.query.filter_by(
        doctor_id=doctor.id,
        patient_id=patient.id,
        status='completed'
    ).all()
    
    return render_template('doctor/add_medical_record.html', patient=patient, doctor=doctor, appointments=appointments)

@app.route('/view-medical-record/<int:record_id>')
@login_required
def view_medical_record(record_id):
    record = MedicalRecord.query.get_or_404(record_id)
    
    # Check access
    if current_user.role == 'patient':
        patient = Patient.query.filter_by(user_id=current_user.id).first()
        if record.patient_id != patient.id:
            flash('Access denied', 'danger')
            return redirect(url_for('dashboard'))
    elif current_user.role == 'doctor':
        doctor = Doctor.query.filter_by(user_id=current_user.id).first()
        if record.doctor_id != doctor.id:
            flash('Access denied', 'danger')
            return redirect(url_for('dashboard'))
    
    return render_template('medical_record.html', record=record)

# ==================== ADMIN ROUTES ====================

@app.route('/admin/patients')
@login_required
def admin_patients():
    if current_user.role != 'admin':
        flash('Access denied', 'danger')
        return redirect(url_for('dashboard'))
    
    patients = Patient.query.order_by(Patient.created_at.desc()).all()
    return render_template('admin/patients.html', patients=patients)

@app.route('/admin/doctors')
@login_required
def admin_doctors():
    if current_user.role != 'admin':
        flash('Access denied', 'danger')
        return redirect(url_for('dashboard'))
    
    doctors = Doctor.query.order_by(Doctor.created_at.desc()).all()
    return render_template('admin/doctors.html', doctors=doctors)

@app.route('/admin/add-doctor', methods=['GET', 'POST'])
@login_required
def admin_add_doctor():
    if current_user.role != 'admin':
        flash('Access denied', 'danger')
        return redirect(url_for('dashboard'))
    
    if request.method == 'POST':
        username = request.form.get('username')
        email = request.form.get('email')
        password = request.form.get('password')
        
        if User.query.filter_by(username=username).first():
            flash('Username already exists', 'danger')
            return render_template('admin/add_doctor.html')
        
        # Create user
        user = User(
            username=username,
            email=email,
            password_hash=generate_password_hash(password),
            role='doctor'
        )
        db.session.add(user)
        db.session.commit()
        
        # Create doctor profile
        doctor = Doctor(
            user_id=user.id,
            doctor_id=Doctor.generate_doctor_id(),
            first_name=request.form.get('first_name'),
            last_name=request.form.get('last_name'),
            specialization=request.form.get('specialization'),
            qualification=request.form.get('qualification'),
            experience=request.form.get('experience'),
            phone=request.form.get('phone'),
            email=email,
            consultation_fee=request.form.get('consultation_fee')
        )
        db.session.add(doctor)
        db.session.commit()
        
        flash('Doctor added successfully', 'success')
        return redirect(url_for('admin_doctors'))
    
    return render_template('admin/add_doctor.html')

@app.route('/admin/appointments')
@login_required
def admin_appointments():
    if current_user.role != 'admin':
        flash('Access denied', 'danger')
        return redirect(url_for('dashboard'))
    
    appointments = Appointment.query.order_by(Appointment.appointment_date.desc()).all()
    return render_template('admin/appointments.html', appointments=appointments)

@app.route('/admin/bills')
@login_required
def admin_bills():
    if current_user.role != 'admin':
        flash('Access denied', 'danger')
        return redirect(url_for('dashboard'))
    
    bills = Bill.query.order_by(Bill.created_at.desc()).all()
    return render_template('admin/bills.html', bills=bills)

@app.route('/admin/create-bill', methods=['GET', 'POST'])
@login_required
def admin_create_bill():
    if current_user.role != 'admin':
        flash('Access denied', 'danger')
        return redirect(url_for('dashboard'))
    
    if request.method == 'POST':
        patient_id = request.form.get('patient_id')
        appointment_id = request.form.get('appointment_id')
        description = request.form.get('description')
        amount = float(request.form.get('amount'))
        discount = float(request.form.get('discount', 0))
        tax = float(request.form.get('tax', 0))
        
        total = amount - discount + tax
        
        bill = Bill(
            bill_id=Bill.generate_bill_id(),
            patient_id=patient_id,
            appointment_id=appointment_id if appointment_id else None,
            description=description,
            amount=amount,
            discount=discount,
            tax=tax,
            total_amount=total,
            status='pending'
        )
        db.session.add(bill)
        db.session.commit()
        
        flash('Bill created successfully', 'success')
        return redirect(url_for('admin_bills'))
    
    patients = Patient.query.all()
    appointments = Appointment.query.all()
    return render_template('admin/create_bill.html', patients=patients, appointments=appointments)

@app.route('/admin/update-bill/<int:bill_id>', methods=['POST'])
@login_required
def admin_update_bill(bill_id):
    if current_user.role != 'admin':
        flash('Access denied', 'danger')
        return redirect(url_for('dashboard'))
    
    bill = Bill.query.get_or_404(bill_id)
    bill.status = request.form.get('status')
    
    if bill.status == 'paid':
        bill.payment_date = datetime.utcnow()
        bill.payment_method = request.form.get('payment_method', 'cash')
    
    db.session.commit()
    flash('Bill updated successfully', 'success')
    return redirect(url_for('admin_bills'))

# ==================== BILLING ROUTES ====================

@app.route('/my-bills')
@login_required
def my_bills():
    if current_user.role != 'patient':
        flash('Access denied', 'danger')
        return redirect(url_for('dashboard'))
    
    patient = Patient.query.filter_by(user_id=current_user.id).first()
    bills = Bill.query.filter_by(patient_id=patient.id).order_by(Bill.created_at.desc()).all() if patient else []
    return render_template('patient/bills.html', bills=bills)

# Error handlers
@app.errorhandler(404)
def not_found(e):
    return render_template('error.html', error='Page not found'), 404

@app.errorhandler(500)
def server_error(e):
    return render_template('error.html', error='Server error'), 500

if __name__ == '__main__':
    app.run(debug=True, port=5000)
