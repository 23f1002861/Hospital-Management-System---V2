from flask import Blueprint, request, jsonify
from flask_jwt_extended import create_access_token, jwt_required, get_jwt_identity
from functools import wraps
from datetime import datetime, timedelta
from datetime import datetime, timedelta
from backend.extensions import db, cache
from backend.models import User, Doctor, Patient, Department, Appointment, Availability, Treatment

api = Blueprint('api', __name__)


# ROLE CHECK DECORATOR
def role_required(role_name):
    def decorator(fn):
        @wraps(fn)
        @jwt_required()
        def wrapper(*args, **kwargs):
            user_id = get_jwt_identity()
            user = User.query.get(user_id)
            if not user or user.role.lower() != role_name.lower():
                return jsonify({"error": "Unauthorized"}), 403
            return fn(*args, **kwargs)
        return wrapper
    return decorator



# AUTH ROUTES
@api.route("/api/register", methods=["POST"])
def register():
    """Patient registration"""  
    data = request.get_json()
    
    # Validate required fields
    required_fields = ['username', 'email', 'password', 'full_name', 'age', 'gender', 'contact_number']
    missing_fields = [field for field in required_fields if field not in data]
    if missing_fields:
        return jsonify({"error": f"Missing required fields: {', '.join(missing_fields)}"}), 400
    
    username = data.get("username")
    email = data.get("email")
    password = data.get("password")

    # Check if user exists
    if User.query.filter_by(username=username).first():
        return jsonify({"error": "Username already exists"}), 400
    
    if User.query.filter_by(email=email).first():
        return jsonify({"error": "Email already exists"}), 400

    # Create user (patient role)
    user = User(username=username, email=email, password=password, role='patient')
    db.session.add(user)
    db.session.flush()
    
    # Create patient profile
    patient = Patient(
        user_id=user.id,
        full_name=data.get('full_name'),
        age=data.get('age'),
        gender=data.get('gender'),
        contact_number=data.get('contact_number'),
        address=data.get('address', '')
    )
    db.session.add(patient)
    db.session.commit()

    return jsonify({
        "message": "Patient registered successfully",
        "user_id": user.id,
        "patient_id": patient.id
    }), 201


@api.route("/api/login", methods=["POST"])
def login():
    """Login for all roles"""
    data = request.get_json()
    username = data.get("username")
    password = data.get("password")

    user = User.query.filter_by(username=username).first()
    if not user or user.password != password:
        return jsonify({"error": "Invalid username or password"}), 401

    access_token = create_access_token(identity=str(user.id))
    
    # Get role-specific data
    role_data = {}
    if user.role == 'patient':
        patient = Patient.query.filter_by(user_id=user.id).first()
        if patient:
            role_data = {
                "patient_id": patient.id,
                "full_name": patient.full_name
            }
    elif user.role == 'doctor':
        doctor = Doctor.query.filter_by(user_id=user.id).first()
        if doctor:
            role_data = {
                "doctor_id": doctor.id,
                "specialization": doctor.specialization
            }

    return jsonify({
        "access_token": access_token,
        "role": user.role,
        "username": user.username,
        "user_id": user.id,
        **role_data
    }), 200


@api.route("/api/me", methods=["GET"])
@jwt_required()
def get_current_user():
    """Get current user profile"""
    user_id = get_jwt_identity()
    user = User.query.get(user_id)
    
    if not user:
        return jsonify({"error": "User not found"}), 404
    
    user_data = {
        "id": user.id,
        "username": user.username,
        "email": user.email,
        "role": user.role
    }
    
    # Add role-specific data
    if user.role == 'patient':
        patient = Patient.query.filter_by(user_id=user.id).first()
        if patient:
            user_data.update({
                "patient_id": patient.id,
                "full_name": patient.full_name,
                "age": patient.age,
                "gender": patient.gender,
                "contact_number": patient.contact_number,
                "address": patient.address
            })
    elif user.role == 'doctor':
        doctor = Doctor.query.filter_by(user_id=user.id).first()
        if doctor:
            user_data.update({
                "doctor_id": doctor.id,
                "specialization": doctor.specialization,
                "department_id": doctor.department_id,
                "experience_years": doctor.experience_years,
                "about": doctor.about,
                "contact_number": doctor.contact_number
            })
    
    return jsonify(user_data), 200



# ADMIN ROUTES

@api.route("/api/admin/dashboard/stats", methods=["GET"])
@role_required('admin')
def admin_dashboard_stats():
    """Get dashboard statistics"""
    total_doctors = Doctor.query.count()
    total_patients = Patient.query.count()
    total_appointments = Appointment.query.count()
    
    # Today's appointments
    today = datetime.now().date()
    today_appointments = Appointment.query.filter_by(date=today).count()
    
    # Appointments by status
    scheduled = Appointment.query.filter_by(status='scheduled').count()
    completed = Appointment.query.filter_by(status='completed').count()
    cancelled = Appointment.query.filter_by(status='cancelled').count()
    
    return jsonify({
        'total_doctors': total_doctors,
        'total_patients': total_patients,
        'total_appointments': total_appointments,
        'today_appointments': today_appointments,
        'appointments_by_status': {
            'scheduled': scheduled,
            'completed': completed,
            'cancelled': cancelled
        }
    }), 200


@api.route("/api/admin/doctors", methods=["GET"])
@role_required('admin')
@cache.cached(timeout=60, key_prefix='all_doctors')
def get_all_doctors():
    """Get all doctors"""
    doctors = Doctor.query.all()
    
    result = []
    for doctor in doctors:
        user = User.query.get(doctor.user_id)
        dept = Department.query.get(doctor.department_id) if doctor.department_id else None
        result.append({
            'id': doctor.id,
            'user_id': doctor.user_id,
            'username': user.username if user else None,
            'email': user.email if user else None,
            'specialization': doctor.specialization,
            'department_id': doctor.department_id,
            'department_name': dept.name if dept else None,
            'experience_years': doctor.experience_years,
            'about': doctor.about,
            'contact_number': doctor.contact_number
        })
    
    return jsonify(result), 200


@api.route("/api/admin/doctors", methods=["POST"])
@role_required('admin')
def add_doctor():
    """Add new doctor"""
    data = request.get_json()
    
    # Validate required fields
    required = ['username', 'email', 'password', 'specialization', 'department_name']
    if not all(field in data for field in required):
        return jsonify({"error": "Missing required fields"}), 400
    
    # Check if username/email exists
    if User.query.filter_by(username=data['username']).first():
        return jsonify({"error": "Username already exists"}), 400
    
    if User.query.filter_by(email=data['email']).first():
        return jsonify({"error": "Email already exists"}), 400
    
    # Find or create department
    dept_name = data['department_name']
    department = Department.query.filter_by(name=dept_name).first()
    if not department:
        department = Department(name=dept_name)
        db.session.add(department)
        db.session.flush()
    
    # Create user account
    user = User(
        username=data['username'],
        email=data['email'],
        password=data['password'],
        role='doctor'
    )
    db.session.add(user)
    db.session.flush()
    
    # Create doctor profile
    doctor = Doctor(
        user_id=user.id,
        specialization=data['specialization'],
        department_id=department.id,
        experience_years=data.get('experience_years', 0),
        about=data.get('about', ''),
        contact_number=data.get('contact_number', '')
    )
    db.session.add(doctor)
    db.session.commit()
    
    cache.delete('all_doctors')
    cache.delete('all_departments')
    return jsonify({
        "message": "Doctor added successfully",
        "doctor_id": doctor.id
    }), 201


@api.route("/api/admin/doctors/<int:doctor_id>", methods=["PUT"])
@role_required('admin')
def update_doctor(doctor_id):
    """Update doctor details"""
    doctor = Doctor.query.get(doctor_id)
    if not doctor:
        return jsonify({"error": "Doctor not found"}), 404
    
    data = request.get_json()
    
    # Update doctor fields
    if 'specialization' in data:
        doctor.specialization = data['specialization']
    
    if 'department_name' in data:
        dept_name = data['department_name']
        department = Department.query.filter_by(name=dept_name).first()
        if not department:
            department = Department(name=dept_name)
            db.session.add(department)
            db.session.flush()
        doctor.department_id = department.id

    if 'experience_years' in data:
        doctor.experience_years = data['experience_years']
    if 'about' in data:
        doctor.about = data['about']
    if 'contact_number' in data:
        doctor.contact_number = data['contact_number']
    
    # Update user email if provided
    if 'email' in data:
        user = User.query.get(doctor.user_id)
        if user:
            user.email = data['email']
    
    db.session.commit()
    
    cache.delete('all_doctors')
    cache.delete('all_departments')
    return jsonify({"message": "Doctor updated successfully"}), 200


@api.route("/api/admin/doctors/<int:doctor_id>", methods=["DELETE"])
@role_required('admin')
def delete_doctor(doctor_id):
    """Delete doctor"""
    doctor = Doctor.query.get(doctor_id)
    if not doctor:
        return jsonify({"error": "Doctor not found"}), 404
    
    user = User.query.get(doctor.user_id)
    
    # Delete doctor first (foreign key)
    db.session.delete(doctor)
    # Then delete user
    if user:
        db.session.delete(user)
    db.session.commit()
    
    cache.delete('all_doctors')
    return jsonify({"message": "Doctor deleted successfully"}), 200

##This is used for admin to see details of particular doctor

@api.route("/api/doctors/<int:doctor_id>", methods=["GET"])
def get_doctor_profile(doctor_id):
    """Get doctor profile (public)"""
    doctor = Doctor.query.get(doctor_id)
    if not doctor:
        return jsonify({"error": "Doctor not found"}), 404
    
    user = User.query.get(doctor.user_id)
    dept = Department.query.get(doctor.department_id) if doctor.department_id else None
    
    total_patients = db.session.query(Appointment.patient_id).filter(
        Appointment.doctor_id == doctor.id
    ).distinct().count()
    
    return jsonify({
        'id': doctor.id,
        'username': user.username if user else None,
        'specialization': doctor.specialization,
        'department_id': doctor.department_id,
        'department_name': dept.name if dept else None,
        'experience_years': doctor.experience_years,
        'about': doctor.about,
        'contact_number': doctor.contact_number,
        'total_patients': total_patients
    }), 200


@api.route("/api/admin/patients", methods=["GET"])
@role_required('admin')
def get_all_patients():
    """Get all patients"""
    patients = Patient.query.all()
    
    result = []
    for patient in patients:
        user = User.query.get(patient.user_id)
        result.append({
            'id': patient.id,
            'user_id': patient.user_id,
            'username': user.username if user else None,
            'email': user.email if user else None,
            'full_name': patient.full_name,
            'age': patient.age,
            'gender': patient.gender,
            'contact_number': patient.contact_number,
            'address': patient.address
        })
    
    return jsonify(result), 200


##This is used for admin to see a particular patient detail.

@api.route("/api/admin/patients/<int:patient_id>", methods=["GET"])
@role_required('admin')
def get_patient_details(patient_id):
    """Get specific patient details"""
    patient = Patient.query.get(patient_id)
    if not patient:
        return jsonify({"error": "Patient not found"}), 404
    
    user = User.query.get(patient.user_id)
    
    appointments = Appointment.query.filter_by(patient_id=patient.id).order_by(
        Appointment.date.desc()
    ).limit(10).all()
    
    appointment_list = []
    for apt in appointments:
        doctor = Doctor.query.get(apt.doctor_id)
        doctor_user = User.query.get(doctor.user_id) if doctor else None
        
        appointment_list.append({
            'id': apt.id,
            'doctor_name': doctor_user.username if doctor_user else None,
            'date': apt.date.isoformat(),
            'time': apt.time.strftime('%H:%M'),
            'status': apt.status
        })
    
    return jsonify({
        'id': patient.id,
        'user_id': patient.user_id,
        'username': user.username if user else None,
        'email': user.email if user else None,
        'full_name': patient.full_name,
        'age': patient.age,
        'gender': patient.gender,
        'contact_number': patient.contact_number,
        'address': patient.address,
        'recent_appointments': appointment_list
    }), 200

@api.route("/api/admin/patients/<int:patient_id>", methods=["PUT"])
@role_required('admin')
def update_patient(patient_id):
    """Update patient details"""
    patient = Patient.query.get(patient_id)
    if not patient:
        return jsonify({"error": "Patient not found"}), 404
    
    data = request.get_json()
    
    if 'full_name' in data:
        patient.full_name = data['full_name']
    if 'age' in data:
        patient.age = data['age']
    if 'gender' in data:
        patient.gender = data['gender']
    if 'contact_number' in data:
        patient.contact_number = data['contact_number']
    if 'address' in data:
        patient.address = data['address']
    
    if 'email' in data:
        user = User.query.get(patient.user_id)
        if user:
            user.email = data['email']
    
    db.session.commit()
    
    return jsonify({"message": "Patient updated successfully"}), 200


@api.route("/api/admin/patients/<int:patient_id>", methods=["DELETE"])
@role_required('admin')
def delete_patient(patient_id):
    """Delete patient"""
    patient = Patient.query.get(patient_id)
    if not patient:
        return jsonify({"error": "Patient not found"}), 404
    
    user = User.query.get(patient.user_id)
    
    db.session.delete(patient)
    if user:
        db.session.delete(user)
    db.session.commit()
    
    return jsonify({"message": "Patient deleted successfully"}), 200


@api.route("/api/admin/patients/<int:patient_id>/history", methods=["GET"])
@role_required('admin')
def get_admin_patient_history(patient_id):
    """Get full patient treatment history for admin"""
    patient = Patient.query.get(patient_id)
    if not patient:
        return jsonify({"error": "Patient not found"}), 404
    
    # Get all completed appointments
    appointments = Appointment.query.filter_by(
        patient_id=patient_id,
        status='completed'
    ).order_by(Appointment.date.desc()).all()
    
    history = []
    for apt in appointments:
        doctor = Doctor.query.get(apt.doctor_id)
        doctor_user = User.query.get(doctor.user_id)
        treatment = Treatment.query.filter_by(appointment_id=apt.id).first()
        
        history.append({
            'appointment_id': apt.id,
            'date': apt.date.isoformat(),
            'time': apt.time.strftime('%H:%M'),
            'doctor_name': doctor_user.username,
            'specialization': doctor.specialization,
            'diagnosis': treatment.diagnosis if treatment else None,
            'prescription': treatment.prescription if treatment else None,
            'notes': treatment.notes if treatment else None
        })
    
    return jsonify(history), 200


@api.route("/api/admin/appointments", methods=["GET"])
@role_required('admin')
def get_all_appointments():
    """Get all appointments"""
    status = request.args.get('status')
    date_str = request.args.get('date')
    
    query = Appointment.query
    
    if status:
        query = query.filter_by(status=status)
    if date_str:
        query = query.filter_by(date=datetime.strptime(date_str, '%Y-%m-%d').date())
    
    appointments = query.order_by(Appointment.date.desc()).all()
    
    result = []
    for apt in appointments:
        patient = Patient.query.get(apt.patient_id)
        doctor = Doctor.query.get(apt.doctor_id)
        doctor_user = User.query.get(doctor.user_id) if doctor else None
        
        result.append({
            'id': apt.id,
            'patient_id': apt.patient_id,
            'patient_name': patient.full_name if patient else None,
            'doctor_id': apt.doctor_id,
            'doctor_name': doctor_user.username if doctor_user else None,
            'doctor_specialization': doctor.specialization if doctor else None,
            'date': apt.date.isoformat(),
            'time': apt.time.strftime('%H:%M'),
            'status': apt.status,
            'created_at': apt.created_at.isoformat()
        })
    
    return jsonify(result), 200


@api.route("/api/admin/appointments/<int:appointment_id>", methods=["DELETE"])
@role_required('admin')
def delete_appointment(appointment_id):
    """Delete appointment"""
    appointment = Appointment.query.get(appointment_id)
    if not appointment:
        return jsonify({"error": "Appointment not found"}), 404
    
    # Delete associated treatment if exists
    treatment = Treatment.query.filter_by(appointment_id=appointment.id).first()
    if treatment:
        db.session.delete(treatment)
        
    db.session.delete(appointment)
    db.session.commit()
    
    return jsonify({"message": "Appointment deleted successfully"}), 200


@api.route("/api/admin/search", methods=["GET"])
@role_required('admin')
def admin_search():
    """Search doctors or patients"""
    search_type = request.args.get('type')  # 'doctor' or 'patient'
    query = request.args.get('query', '')
    
    if not query:
        return jsonify({"error": "Search query required"}), 400
    
    if search_type == 'doctor':
        doctors = Doctor.query.filter(
            Doctor.specialization.ilike(f'%{query}%')
        ).all()
        
        result = []
        for doctor in doctors:
            user = User.query.get(doctor.user_id)
            dept = Department.query.get(doctor.department_id) if doctor.department_id else None
            
            # Also search by username
            if user and query.lower() in user.username.lower():
                result.append({
                    'id': doctor.id,
                    'username': user.username,
                    'specialization': doctor.specialization,
                    'department_name': dept.name if dept else None,
                    'contact_number': doctor.contact_number
                })
            elif query.lower() in doctor.specialization.lower():
                result.append({
                    'id': doctor.id,
                    'username': user.username if user else None,
                    'specialization': doctor.specialization,
                    'department_name': dept.name if dept else None,
                    'contact_number': doctor.contact_number
                })
        
        return jsonify(result), 200
    
    elif search_type == 'patient':
        patients = Patient.query.filter(
            (Patient.full_name.ilike(f'%{query}%')) |
            (Patient.contact_number.ilike(f'%{query}%'))
        ).all()
        
        result = []
        for patient in patients:
            user = User.query.get(patient.user_id)
            result.append({
                'id': patient.id,
                'username': user.username if user else None,
                'full_name': patient.full_name,
                'age': patient.age,
                'gender': patient.gender,
                'contact_number': patient.contact_number
            })
        
        return jsonify(result), 200
    
    else:
        return jsonify({"error": "Invalid search type"}), 400



# DEPARTMENT ROUTES (PUBLIC)

@api.route("/api/departments", methods=["GET"])
@cache.cached(timeout=300, key_prefix='all_departments')
def get_departments():
    """Get all departments"""
    departments = Department.query.all()
    
    result = []
    for dept in departments:
        doctor_count = Doctor.query.filter_by(department_id=dept.id).count()
        result.append({
            'id': dept.id,
            'name': dept.name,
            'description': dept.description,
            'doctor_count': doctor_count
        })
    
    return jsonify(result), 200



# DOCTOR ROUTES

@api.route("/api/doctor/dashboard", methods=["GET"])
@role_required('doctor')
def doctor_dashboard():
    """Get doctor dashboard"""
    user_id = get_jwt_identity()
    user = User.query.get(user_id)
    doctor = Doctor.query.filter_by(user_id=user_id).first()
    
    if not doctor:
        return jsonify({"error": "Doctor profile not found"}), 404
    
    # Get today's date
    today = datetime.now().date()
    
    # Upcoming appointments
    upcoming = Appointment.query.filter(
        Appointment.doctor_id == doctor.id,
        Appointment.date >= today,
        Appointment.status == 'scheduled'
    ).order_by(Appointment.date, Appointment.time).all()
    
    # Total patients (unique)
    total_patients = db.session.query(Appointment.patient_id).filter(
        Appointment.doctor_id == doctor.id
    ).distinct().count()
    
    # Total appointments
    total_appointments = Appointment.query.filter_by(doctor_id=doctor.id).count()
    
    upcoming_list = []
    for apt in upcoming:
        patient = Patient.query.get(apt.patient_id)
        upcoming_list.append({
            'id': apt.id,
            'patient_id': apt.patient_id,
            'patient_name': patient.full_name if patient else None,
            'date': apt.date.isoformat(),
            'time': apt.time.strftime('%H:%M')
        })
    
    return jsonify({
        'doctor_id': doctor.id,
        'username': user.username,
        'specialization': doctor.specialization,
        'upcoming_appointments': upcoming_list,
        'total_patients': total_patients,
        'total_appointments': total_appointments
    }), 200


@api.route("/api/doctor/appointments", methods=["GET"])
@role_required('doctor')
def doctor_appointments():
    """Get all doctor's appointments"""
    user_id = get_jwt_identity()
    doctor = Doctor.query.filter_by(user_id=user_id).first()
    
    status = request.args.get('status')
    
    query = Appointment.query.filter_by(doctor_id=doctor.id)
    
    if status:
        query = query.filter_by(status=status)
    
    appointments = query.order_by(Appointment.date.desc()).all()
    
    result = []
    for apt in appointments:
        patient = Patient.query.get(apt.patient_id)
        treatment = Treatment.query.filter_by(appointment_id=apt.id).first()
        
        result.append({
            'id': apt.id,
            'patient_id': apt.patient_id,
            'patient_name': patient.full_name if patient else None,
            'patient_age': patient.age if patient else None,
            'patient_gender': patient.gender if patient else None,
            'date': apt.date.isoformat(),
            'time': apt.time.strftime('%H:%M'),
            'status': apt.status,
            'has_treatment': treatment is not None
        })
    
    return jsonify(result), 200


@api.route("/api/doctor/appointments/<int:appointment_id>/complete", methods=["PUT"])
@role_required('doctor')
def complete_appointment(appointment_id):
    """Mark appointment as completed"""
    user_id = get_jwt_identity()
    doctor = Doctor.query.filter_by(user_id=user_id).first()
    
    appointment = Appointment.query.get(appointment_id)
    
    if not appointment:
        return jsonify({"error": "Appointment not found"}), 404
    
    if appointment.doctor_id != doctor.id:
        return jsonify({"error": "Unauthorized"}), 403
    
    appointment.status = 'completed'
    db.session.commit()
    
    return jsonify({"message": "Appointment marked as completed"}), 200


@api.route("/api/doctor/treatments", methods=["POST"])
@role_required('doctor')
def add_treatment():
    """Add treatment for appointment"""
    user_id = get_jwt_identity()
    doctor = Doctor.query.filter_by(user_id=user_id).first()
    
    data = request.get_json()
    
    required = ['appointment_id', 'diagnosis']
    if not all(field in data for field in required):
        return jsonify({"error": "Missing required fields"}), 400
    
    appointment = Appointment.query.get(data['appointment_id'])
    
    if not appointment:
        return jsonify({"error": "Appointment not found"}), 404
    
    if appointment.doctor_id != doctor.id:
        return jsonify({"error": "Unauthorized"}), 403
    
    # Check if treatment exists
    existing = Treatment.query.filter_by(appointment_id=appointment.id).first()
    if existing:
        # Update existing
        existing.diagnosis = data['diagnosis']
        existing.prescription = data.get('prescription', '')
        existing.notes = data.get('notes', '')
    else:
        # Create new
        treatment = Treatment(
            appointment_id=appointment.id,
            diagnosis=data['diagnosis'],
            prescription=data.get('prescription', ''),
            notes=data.get('notes', '')
        )
        db.session.add(treatment)
    
    # Mark as completed
    appointment.status = 'completed'
    db.session.commit()
    
    return jsonify({"message": "Treatment added successfully"}), 201


@api.route("/api/doctor/patients/<int:patient_id>/history", methods=["GET"])
@role_required('doctor')
def get_patient_history(patient_id):
    """Get patient treatment history"""
    user_id = get_jwt_identity()
    doctor = Doctor.query.filter_by(user_id=user_id).first()
    
    patient = Patient.query.get(patient_id)
    if not patient:
        return jsonify({"error": "Patient not found"}), 404
    
    # Get completed appointments with this doctor
    appointments = Appointment.query.filter_by(
        patient_id=patient_id,
        doctor_id=doctor.id,
        status='completed'
    ).order_by(Appointment.date.desc()).all()
    
    history = []
    for apt in appointments:
        treatment = Treatment.query.filter_by(appointment_id=apt.id).first()
        
        history.append({
            'appointment_id': apt.id,
            'date': apt.date.isoformat(),
            'diagnosis': treatment.diagnosis if treatment else None,
            'prescription': treatment.prescription if treatment else None,
            'notes': treatment.notes if treatment else None
        })
    
    return jsonify({
        'patient_id': patient.id,
        'patient_name': patient.full_name,
        'patient_age': patient.age,
        'patient_gender': patient.gender,
        'treatment_history': history
    }), 200


@api.route("/api/doctor/availability", methods=["POST"])
@role_required('doctor')
def set_doctor_availability():
    """Set doctor availability"""
    user_id = get_jwt_identity()
    doctor = Doctor.query.filter_by(user_id=user_id).first()
    
    data = request.get_json()
    
    # Expecting array: [{date, start_time, end_time, is_booked}]
    if not isinstance(data, list):
        return jsonify({"error": "Expected array of availability data"}), 400
    
    for item in data:
        date = datetime.strptime(item['date'], '%Y-%m-%d').date()
        start_time = datetime.strptime(item['start_time'], '%H:%M').time()
        end_time = datetime.strptime(item['end_time'], '%H:%M').time()
        
        # Check if exists
        existing = Availability.query.filter_by(
            doctor_id=doctor.id,
            date=date
        ).first()
        
        if existing:
            existing.start_time = start_time
            existing.end_time = end_time
            existing.is_booked = item.get('is_booked', False)
        else:
            availability = Availability(
                doctor_id=doctor.id,
                date=date,
                start_time=start_time,
                end_time=end_time,
                is_booked=item.get('is_booked', False)
            )
            db.session.add(availability)
    
    db.session.commit()
    
    return jsonify({"message": "Availability updated successfully"}), 200

@api.route("/api/doctor/patients", methods=["GET"])
@role_required('doctor')
def get_doctor_patients():
    """Get all patients assigned to this doctor"""
    user_id = get_jwt_identity()
    doctor = Doctor.query.filter_by(user_id=user_id).first()
    
    patient_ids = db.session.query(Appointment.patient_id).filter(
        Appointment.doctor_id == doctor.id
    ).distinct().all()
    
    patients_list = []
    for (patient_id,) in patient_ids:
        patient = Patient.query.get(patient_id)
        if patient:
            last_apt = Appointment.query.filter_by(
                patient_id=patient_id,
                doctor_id=doctor.id
            ).order_by(Appointment.date.desc()).first()
            
            total_apts = Appointment.query.filter_by(
                patient_id=patient_id,
                doctor_id=doctor.id
            ).count()
            
            patients_list.append({
                'patient_id': patient.id,
                'full_name': patient.full_name,
                'age': patient.age,
                'gender': patient.gender,
                'contact_number': patient.contact_number,
                'total_appointments': total_apts,
                'last_visit': last_apt.date.isoformat() if last_apt else None
            })


@api.route("/api/doctor/availability", methods=["GET"])
@role_required('doctor')
def get_doctor_own_availability():
    """Get doctor's own availability"""
    user_id = get_jwt_identity()
    doctor = Doctor.query.filter_by(user_id=user_id).first()
    
    today = datetime.now().date()
    
    availability = Availability.query.filter(
        Availability.doctor_id == doctor.id,
        Availability.date >= today
    ).order_by(Availability.date).limit(7).all()
    
    result = []
    for av in availability:
        result.append({
            'id': av.id,
            'date': av.date.isoformat(),
            'start_time': av.start_time.strftime('%H:%M'),
            'end_time': av.end_time.strftime('%H:%M'),
            'is_booked': av.is_booked
        })
    
    return jsonify(result), 200



# PATIENT ROUTES

@api.route("/api/patient/dashboard", methods=["GET"])
@role_required('patient')
def patient_dashboard():
    """Get patient dashboard"""
    user_id = get_jwt_identity()
    user = User.query.get(user_id)
    patient = Patient.query.filter_by(user_id=user_id).first()
    
    if not patient:
        return jsonify({"error": "Patient profile not found"}), 404
    
    # Upcoming appointments
    today = datetime.now().date()
    upcoming = Appointment.query.filter(
        Appointment.patient_id == patient.id,
        Appointment.date >= today,
        Appointment.status == 'scheduled'
    ).order_by(Appointment.date, Appointment.time).all()
    
    upcoming_list = []
    for apt in upcoming:
        doctor = Doctor.query.get(apt.doctor_id)
        doctor_user = User.query.get(doctor.user_id) if doctor else None
        dept = Department.query.get(doctor.department_id) if doctor and doctor.department_id else None
        
        upcoming_list.append({
            'id': apt.id,
            'doctor_id': apt.doctor_id,
            'doctor_name': doctor_user.username if doctor_user else None,
            'specialization': doctor.specialization if doctor else None,
            'department_name': dept.name if dept else None,
            'date': apt.date.isoformat(),
            'time': apt.time.strftime('%H:%M'),
            'status': apt.status
        })
    
    # Total appointments
    total_appointments = Appointment.query.filter_by(patient_id=patient.id).count()
    
    return jsonify({
        'patient_id': patient.id,
        'full_name': patient.full_name,
        'upcoming_appointments': upcoming_list,
        'total_appointments': total_appointments
    }), 200


@api.route("/api/patient/doctors", methods=["GET"])
@role_required('patient')
def search_doctors():
    """Search doctors"""
    specialization = request.args.get('specialization')
    department_id = request.args.get('department_id')
    
    query = Doctor.query
    
    if specialization:
        query = query.filter(Doctor.specialization.ilike(f'%{specialization}%'))
    
    if department_id:
        query = query.filter(Doctor.department_id == department_id)
    
    doctors = query.all()
    
    result = []
    for doctor in doctors:
        user = User.query.get(doctor.user_id)
        dept = Department.query.get(doctor.department_id) if doctor.department_id else None
        result.append({
            'id': doctor.id,
            'username': user.username if user else None,
            'specialization': doctor.specialization,
            'department_id': doctor.department_id,
            'department_name': dept.name if dept else None,
            'experience_years': doctor.experience_years,
            'about': doctor.about
        })
    
    return jsonify(result), 200


@api.route("/api/patient/doctors/<int:doctor_id>/availability", methods=["GET"])
@role_required('patient')
def get_doctor_availability_patient(doctor_id):
    """Get doctor availability for booking"""
    today = datetime.now().date()
    
    availability = Availability.query.filter(
        Availability.doctor_id == doctor_id,
        Availability.date >= today,
        Availability.is_booked == False
    ).order_by(Availability.date).limit(7).all()
    
    result = []
    for av in availability:
        # Check existing appointments
        existing_appointments = Appointment.query.filter(
            Appointment.doctor_id == doctor_id,
            Appointment.date == av.date,
            Appointment.status == 'scheduled'
        ).all()
        
        booked_times = [apt.time for apt in existing_appointments]
        
        result.append({
            'date': av.date.isoformat(),
            'start_time': av.start_time.strftime('%H:%M'),
            'end_time': av.end_time.strftime('%H:%M'),
            'is_booked': av.is_booked,
            'booked_times': [t.strftime('%H:%M') for t in booked_times]
        })
    
    return jsonify(result), 200


@api.route("/api/patient/appointments", methods=["POST"])
@role_required('patient')
def book_appointment():
    """Book appointment"""
    user_id = get_jwt_identity()
    patient = Patient.query.filter_by(user_id=user_id).first()
    
    data = request.get_json()
    
    required = ['doctor_id', 'date', 'time']
    if not all(field in data for field in required):
        return jsonify({"error": "Missing required fields"}), 400
    
    doctor_id = data['doctor_id']
    apt_date = datetime.strptime(data['date'], '%Y-%m-%d').date()
    apt_time = datetime.strptime(data['time'], '%H:%M').time()
    
    # Validation: within 7 days
    today = datetime.now().date()
    if apt_date < today or apt_date > today + timedelta(days=7):
        return jsonify({"error": "Appointment must be within next 7 days"}), 400
    
    # Check doctor availability
    availability = Availability.query.filter_by(
        doctor_id=doctor_id,
        date=apt_date,
        is_booked=False
    ).first()
    
    if not availability:
        return jsonify({"error": "Doctor not available on this date"}), 400
    
    # Check time within range
    if apt_time < availability.start_time or apt_time >= availability.end_time:
        return jsonify({"error": "Time slot not within doctor's availability"}), 400
    
    # Check doctor conflict
    existing_doctor_apt = Appointment.query.filter_by(
        doctor_id=doctor_id,
        date=apt_date,
        time=apt_time,
        status='scheduled'
    ).first()
    
    if existing_doctor_apt:
        return jsonify({"error": "Doctor already has an appointment at this time"}), 400
    
    # Check patient conflict
    existing_patient_apt = Appointment.query.filter_by(
        patient_id=patient.id,
        date=apt_date,
        time=apt_time,
        status='scheduled'
    ).first()
    
    if existing_patient_apt:
        return jsonify({"error": "You already have an appointment at this time"}), 400
    
    # Create appointment
    appointment = Appointment(
        patient_id=patient.id,
        doctor_id=doctor_id,
        date=apt_date,
        time=apt_time,
        status='scheduled'
    )
    
    db.session.add(appointment)
    db.session.commit()
    
    return jsonify({
        "message": "Appointment booked successfully",
        "appointment_id": appointment.id
    }), 201


@api.route("/api/patient/appointments/<int:appointment_id>/cancel", methods=["PUT"])
@role_required('patient')
def cancel_appointment(appointment_id):
    """Cancel appointment"""
    user_id = get_jwt_identity()
    patient = Patient.query.filter_by(user_id=user_id).first()
    
    appointment = Appointment.query.get(appointment_id)
    
    if not appointment:
        return jsonify({"error": "Appointment not found"}), 404
    
    if appointment.patient_id != patient.id:
        return jsonify({"error": "Unauthorized"}), 403
    
    if appointment.status != 'scheduled':
        return jsonify({"error": "Cannot cancel this appointment"}), 400
    
    appointment.status = 'cancelled'
    db.session.commit()
    
    return jsonify({"message": "Appointment cancelled successfully"}), 200


@api.route("/api/patient/appointments/history", methods=["GET"])
@role_required('patient')
def get_appointment_history():
    """Get appointment history"""
    user_id = get_jwt_identity()
    patient = Patient.query.filter_by(user_id=user_id).first()
    
    appointments = Appointment.query.filter_by(patient_id=patient.id).order_by(
        Appointment.date.desc()
    ).all()
    
    result = []
    for apt in appointments:
        doctor = Doctor.query.get(apt.doctor_id)
        doctor_user = User.query.get(doctor.user_id) if doctor else None
        dept = Department.query.get(doctor.department_id) if doctor and doctor.department_id else None
        treatment = Treatment.query.filter_by(appointment_id=apt.id).first()
        
        result.append({
            'id': apt.id,
            'doctor_name': doctor_user.username if doctor_user else None,
            'specialization': doctor.specialization if doctor else None,
            'department_name': dept.name if dept else None,
            'date': apt.date.isoformat(),
            'time': apt.time.strftime('%H:%M'),
            'status': apt.status,
            'diagnosis': treatment.diagnosis if treatment else None,
            'prescription': treatment.prescription if treatment else None
        })
    
    return jsonify(result), 200


@api.route("/api/patient/appointments/<int:appointment_id>/reschedule", methods=["PUT"])
@role_required('patient')
def reschedule_appointment(appointment_id):
    """Reschedule an appointment"""
    user_id = get_jwt_identity()
    patient = Patient.query.filter_by(user_id=user_id).first()
    
    appointment = Appointment.query.get(appointment_id)
    
    if not appointment:
        return jsonify({"error": "Appointment not found"}), 404
    
    if appointment.patient_id != patient.id:
        return jsonify({"error": "Unauthorized"}), 403
    
    if appointment.status != 'scheduled':
        return jsonify({"error": "Cannot reschedule this appointment"}), 400
    
    data = request.get_json()
    
    required = ['date', 'time']
    if not all(field in data for field in required):
        return jsonify({"error": "Missing required fields"}), 400
    
    new_date = datetime.strptime(data['date'], '%Y-%m-%d').date()
    new_time = datetime.strptime(data['time'], '%H:%M').time()
    
    today = datetime.now().date()
    if new_date < today or new_date > today + timedelta(days=7):
        return jsonify({"error": "Appointment must be within next 7 days"}), 400
    
    availability = Availability.query.filter_by(
        doctor_id=appointment.doctor_id,
        date=new_date,
        is_booked=False
    ).first()
    
    if not availability:
        return jsonify({"error": "Doctor not available on this date"}), 400
    
    if new_time < availability.start_time or new_time >= availability.end_time:
        return jsonify({"error": "Time slot not within doctor's availability"}), 400
    
    existing_apt = Appointment.query.filter_by(
        doctor_id=appointment.doctor_id,
        date=new_date,
        time=new_time,
        status='scheduled'
    ).first()
    
    if existing_apt and existing_apt.id != appointment_id:
        return jsonify({"error": "Doctor already has an appointment at this time"}), 400
    
    appointment.date = new_date
    appointment.time = new_time
    db.session.commit()
    
    return jsonify({"message": "Appointment rescheduled successfully"}), 200

@api.route("/api/patient/treatments/history", methods=["GET"])
@role_required('patient')
def get_treatment_history():
    """Get treatment history"""
    user_id = get_jwt_identity()
    patient = Patient.query.filter_by(user_id=user_id).first()
    
    # Get completed appointments with treatments
    appointments = Appointment.query.filter_by(
        patient_id=patient.id,
        status='completed'
    ).order_by(Appointment.date.desc()).all()
    
    result = []
    for apt in appointments:
        treatment = Treatment.query.filter_by(appointment_id=apt.id).first()
        if treatment:
            doctor = Doctor.query.get(apt.doctor_id)
            doctor_user = User.query.get(doctor.user_id) if doctor else None
            
            result.append({
                'appointment_id': apt.id,
                'date': apt.date.isoformat(),
                'doctor_name': doctor_user.username if doctor_user else None,
                'doctor_specialization': doctor.specialization if doctor else None,
                'diagnosis': treatment.diagnosis,
                'prescription': treatment.prescription,
                'notes': treatment.notes
            })
    
    return jsonify(result), 200


@api.route("/api/patient/profile", methods=["PUT"])
@role_required('patient')
def update_patient_profile():
    """Update patient profile"""
    user_id = get_jwt_identity()
    patient = Patient.query.filter_by(user_id=user_id).first()
    
    data = request.get_json()
    
    if 'full_name' in data:
        patient.full_name = data['full_name']
    if 'age' in data:
        patient.age = data['age']
    if 'gender' in data:
        patient.gender = data['gender']
    if 'contact_number' in data:
        patient.contact_number = data['contact_number']
    if 'address' in data:
        patient.address = data['address']
    
    db.session.commit()
    
    return jsonify({"message": "Profile updated successfully"}), 200


@api.route("/api/patient/export", methods=["POST"])
@role_required('patient')
def export_data():
    """Trigger CSV export"""
    user_id = get_jwt_identity()
    user = User.query.get(user_id)
    patient = Patient.query.filter_by(user_id=user_id).first()
    
    from backend.tasks import export_patient_history
    export_patient_history.delay(patient.id, user.email)
    
    return jsonify({"message": "Export started. You will receive an email shortly."}), 200

