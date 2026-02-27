"""
Database models for Hospital Management System
"""
from flask_sqlalchemy import SQLAlchemy
from flask_login import LoginManager, UserMixin
from datetime import datetime
import uuid

db = SQLAlchemy()

class User(db.Model, UserMixin):
    """User model for authentication"""
    __tablename__ = 'users'
    
    id = db.Column(db.Integer, primary_key=True)
    username = db.Column(db.String(80), unique=True, nullable=False)
    email = db.Column(db.String(120), unique=True, nullable=False)
    password_hash = db.Column(db.String(256), nullable=False)
    role = db.Column(db.String(20), nullable=False)  # patient, doctor, admin
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    
    # Relationships
    patient = db.relationship('Patient', backref='user', uselist=False)
    doctor = db.relationship('Doctor', backref='user', uselist=False)
    
    def __repr__(self):
        return f'<User {self.username} ({self.role})>'

class Patient(db.Model):
    """Patient model for storing patient information"""
    __tablename__ = 'patients'
    
    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey('users.id'), unique=True)
    patient_id = db.Column(db.String(20), unique=True, nullable=False)  # Unique patient ID like HMS001
    first_name = db.Column(db.String(50), nullable=False)
    last_name = db.Column(db.String(50), nullable=False)
    date_of_birth = db.Column(db.Date, nullable=False)
    gender = db.Column(db.String(10), nullable=False)
    phone = db.Column(db.String(20), nullable=False)
    email = db.Column(db.String(120))
    address = db.Column(db.Text)
    blood_type = db.Column(db.String(5))
    allergies = db.Column(db.Text)
    medical_history = db.Column(db.Text)
    emergency_contact = db.Column(db.String(100))
    emergency_phone = db.Column(db.String(20))
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    
    # Relationships
    appointments = db.relationship('Appointment', backref='patient', lazy=True)
    medical_records = db.relationship('MedicalRecord', backref='patient', lazy=True)
    bills = db.relationship('Bill', backref='patient', lazy=True)
    
    @staticmethod
    def generate_patient_id():
        """Generate unique patient ID"""
        last_patient = Patient.query.order_by(Patient.id.desc()).first()
        if last_patient:
            num = int(last_patient.patient_id.replace('HMS', '')) + 1
            return f'HMS{str(num).zfill(4)}'
        return 'HMS0001'
    
    def __repr__(self):
        return f'<Patient {self.patient_id} - {self.first_name} {self.last_name}>'

class Doctor(db.Model):
    """Doctor model for storing doctor information"""
    __tablename__ = 'doctors'
    
    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey('users.id'), unique=True)
    doctor_id = db.Column(db.String(20), unique=True, nullable=False)  # Unique doctor ID
    first_name = db.Column(db.String(50), nullable=False)
    last_name = db.Column(db.String(50), nullable=False)
    specialization = db.Column(db.String(100), nullable=False)
    qualification = db.Column(db.String(200))
    experience = db.Column(db.Integer)  # Years of experience
    phone = db.Column(db.String(20))
    email = db.Column(db.String(120))
    bio = db.Column(db.Text)
    consultation_fee = db.Column(db.Float, default=0.0)
    is_available = db.Column(db.Boolean, default=True)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    
    # Relationships
    appointments = db.relationship('Appointment', backref='doctor', lazy=True)
    medical_records = db.relationship('MedicalRecord', backref='doctor', lazy=True)
    availability = db.relationship('DoctorAvailability', backref='doctor', lazy=True)
    
    @staticmethod
    def generate_doctor_id():
        """Generate unique doctor ID"""
        last_doctor = Doctor.query.order_by(Doctor.id.desc()).first()
        if last_doctor:
            num = int(last_doctor.doctor_id.replace('DOC', '')) + 1
            return f'DOC{str(num).zfill(4)}'
        return 'DOC0001'
    
    def __repr__(self):
        return f'<Doctor {self.doctor_id} - Dr. {self.first_name} {self.last_name}>'

class DoctorAvailability(db.Model):
    """Doctor availability schedule"""
    __tablename__ = 'doctor_availability'
    
    id = db.Column(db.Integer, primary_key=True)
    doctor_id = db.Column(db.Integer, db.ForeignKey('doctors.id'), nullable=False)
    day_of_week = db.Column(db.Integer, nullable=False)  # 0=Monday, 6=Sunday
    start_time = db.Column(db.Time, nullable=False)
    end_time = db.Column(db.Time, nullable=False)
    is_available = db.Column(db.Boolean, default=True)
    
    def __repr__(self):
        return f'<Availability Doc:{self.doctor_id} Day:{self.day_of_week}>'

class Appointment(db.Model):
    """Appointment model for scheduling"""
    __tablename__ = 'appointments'
    
    id = db.Column(db.Integer, primary_key=True)
    appointment_id = db.Column(db.String(20), unique=True, nullable=False)
    patient_id = db.Column(db.Integer, db.ForeignKey('patients.id'), nullable=False)
    doctor_id = db.Column(db.Integer, db.ForeignKey('doctors.id'), nullable=False)
    appointment_date = db.Column(db.Date, nullable=False)
    appointment_time = db.Column(db.Time, nullable=False)
    status = db.Column(db.String(20), default='scheduled')  # scheduled, confirmed, completed, cancelled
    reason = db.Column(db.Text)
    notes = db.Column(db.Text)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    
    # Relationships
    bills = db.relationship('Bill', backref='appointment', lazy=True)
    
    @staticmethod
    def generate_appointment_id():
        """Generate unique appointment ID"""
        last_appt = Appointment.query.order_by(Appointment.id.desc()).first()
        if last_appt:
            num = int(last_appt.appointment_id.replace('APT', '')) + 1
            return f'APT{str(num).zfill(6)}'
        return 'APT000001'
    
    def __repr__(self):
        return f'<Appointment {self.appointment_id}>'

class MedicalRecord(db.Model):
    """Medical records for patients"""
    __tablename__ = 'medical_records'
    
    id = db.Column(db.Integer, primary_key=True)
    record_id = db.Column(db.String(20), unique=True, nullable=False)
    patient_id = db.Column(db.Integer, db.ForeignKey('patients.id'), nullable=False)
    doctor_id = db.Column(db.Integer, db.ForeignKey('doctors.id'), nullable=False)
    appointment_id = db.Column(db.Integer, db.ForeignKey('appointments.id'))
    diagnosis = db.Column(db.Text, nullable=False)
    symptoms = db.Column(db.Text)
    prescription = db.Column(db.Text)
    treatment = db.Column(db.Text)
    notes = db.Column(db.Text)
    record_date = db.Column(db.DateTime, default=datetime.utcnow)
    
    @staticmethod
    def generate_record_id():
        """Generate unique medical record ID"""
        last_record = MedicalRecord.query.order_by(MedicalRecord.id.desc()).first()
        if last_record:
            num = int(last_record.record_id.replace('MR', '')) + 1
            return f'MR{str(num).zfill(6)}'
        return 'MR000001'
    
    def __repr__(self):
        return f'<MedicalRecord {self.record_id}>'

class Bill(db.Model):
    """Billing model for invoices"""
    __tablename__ = 'bills'
    
    id = db.Column(db.Integer, primary_key=True)
    bill_id = db.Column(db.String(20), unique=True, nullable=False)
    patient_id = db.Column(db.Integer, db.ForeignKey('patients.id'), nullable=False)
    appointment_id = db.Column(db.Integer, db.ForeignKey('appointments.id'))
    doctor_id = db.Column(db.Integer, db.ForeignKey('doctors.id'))
    description = db.Column(db.Text, nullable=False)
    amount = db.Column(db.Float, nullable=False)
    discount = db.Column(db.Float, default=0.0)
    tax = db.Column(db.Float, default=0.0)
    total_amount = db.Column(db.Float, nullable=False)
    status = db.Column(db.String(20), default='pending')  # pending, paid, cancelled
    payment_method = db.Column(db.String(50))
    payment_date = db.Column(db.DateTime)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    
    @staticmethod
    def generate_bill_id():
        """Generate unique bill ID"""
        last_bill = Bill.query.order_by(Bill.id.desc()).first()
        if last_bill:
            num = int(last_bill.bill_id.replace('BILL', '')) + 1
            return f'BILL{str(num).zfill(6)}'
        return 'BILL000001'
    
    def __repr__(self):
        return f'<Bill {self.bill_id}>'

def init_db(app):
    """Initialize database with app context"""
    db.init_app(app)
    with app.app_context():
        db.create_all()
        # Create default admin user if not exists
        create_default_admin(app)

def create_default_admin(app):
    """Create default admin user"""
    from werkzeug.security import generate_password_hash
    
    admin = User.query.filter_by(username='admin').first()
    if not admin:
        admin = User(
            username='admin',
            email='admin@hms.com',
            password_hash=generate_password_hash('admin123'),
            role='admin'
        )
        db.session.add(admin)
        db.session.commit()
        print("Default admin created: username='admin', password='admin123'")
