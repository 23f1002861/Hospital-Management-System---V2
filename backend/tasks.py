from backend.workers import celery
from backend.models import User, Appointment, Patient, Treatment, Doctor
from backend.database import db
from datetime import datetime, timedelta
import csv
import os
import smtplib
from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart

# Mock email sending for now
from flask import current_app
from email.mime.application import MIMEApplication

def send_email(to_email, subject, body, attachment_path=None):
    msg = MIMEMultipart()
    msg['From'] = "noreply@hms.com"
    msg['To'] = to_email
    msg['Subject'] = subject
    
    msg.attach(MIMEText(body, 'html'))
    
    if attachment_path:
        with open(attachment_path, "rb") as f:
            part = MIMEApplication(f.read(), Name=os.path.basename(attachment_path))
        part['Content-Disposition'] = f'attachment; filename="{os.path.basename(attachment_path)}"'
        msg.attach(part)
    
    try:
        # Connect to MailHog
        with smtplib.SMTP('localhost', 1025) as server:
            server.send_message(msg)
        print(f"Email sent to {to_email} via MailHog")
        return True
    except Exception as e:
        print(f"Failed to send email: {e}")
        return False

@celery.task
def send_daily_reminders():
    """Send daily reminders for appointments"""
    today = datetime.now().date()
    appointments = Appointment.query.filter_by(date=today, status='scheduled').all()
    
    for apt in appointments:
        patient = Patient.query.get(apt.patient_id)
        user = User.query.get(patient.user_id)
        doctor = Doctor.query.get(apt.doctor_id)
        doctor_user = User.query.get(doctor.user_id)
        
        subject = "Appointment Reminder"
        body = f"Hello {patient.full_name},\n\nYou have an appointment with Dr. {doctor_user.username} today at {apt.time.strftime('%H:%M')}.\n\nPlease be on time."
        
        send_email(user.email, subject, body)
    
    return f"Sent reminders for {len(appointments)} appointments"

@celery.task
def send_monthly_report():
    """Send monthly activity report to doctors"""
    doctors = Doctor.query.all()
    
    # Calculate last month
    today = datetime.now().date()
    first = today.replace(day=1)
    last_month = first - timedelta(days=1)
    start_date = last_month.replace(day=1)
    
    for doctor in doctors:
        user = User.query.get(doctor.user_id)
        
        appointments = Appointment.query.filter(
            Appointment.doctor_id == doctor.id,
            Appointment.date >= start_date,
            Appointment.date <= last_month,
            Appointment.status == 'completed'
        ).all()
        
        if not appointments:
            continue
            
        subject = f"Monthly Activity Report - {last_month.strftime('%B %Y')}"
        
        html_body = f"<h1>Monthly Report for Dr. {user.username}</h1>"
        html_body += f"<p>Total Completed Appointments: {len(appointments)}</p>"
        html_body += "<ul>"
        
        for apt in appointments:
            patient = Patient.query.get(apt.patient_id)
            treatment = Treatment.query.filter_by(appointment_id=apt.id).first()
            diagnosis = treatment.diagnosis if treatment else "N/A"
            
            html_body += f"<li>{apt.date}: {patient.full_name} - Diagnosis: {diagnosis}</li>"
            
        html_body += "</ul>"
        
        send_email(user.email, subject, html_body)
        
    return "Sent monthly reports"

@celery.task
def export_patient_history(patient_id, user_email):
    """Export patient treatment history to CSV"""
    patient = Patient.query.get(patient_id)
    if not patient:
        return "Patient not found"
        
    appointments = Appointment.query.filter_by(patient_id=patient.id, status='completed').all()
    
    filename = f"patient_history_{patient_id}_{datetime.now().strftime('%Y%m%d%H%M%S')}.csv"
    filepath = os.path.join('backend', 'exports', filename)
    
    os.makedirs(os.path.dirname(filepath), exist_ok=True)
    
    with open(filepath, 'w', newline='') as csvfile:
        fieldnames = ['Date', 'Doctor', 'Diagnosis', 'Prescription', 'Notes']
        writer = csv.DictWriter(csvfile, fieldnames=fieldnames)
        
        writer.writeheader()
        for apt in appointments:
            doctor = Doctor.query.get(apt.doctor_id)
            doctor_user = User.query.get(doctor.user_id)
            treatment = Treatment.query.filter_by(appointment_id=apt.id).first()
            
            writer.writerow({
                'Date': apt.date,
                'Doctor': doctor_user.username,
                'Diagnosis': treatment.diagnosis if treatment else '',
                'Prescription': treatment.prescription if treatment else '',
                'Notes': treatment.notes if treatment else ''
            })
            
    # Send email with attachment
    subject = "Your Treatment History Export"
    body = "Please find attached your treatment history."
    send_email(user_email, subject, body, filepath)
    
    return f"Exported history for patient {patient_id}"
