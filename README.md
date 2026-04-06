# Horizon Care - Hospital Management System

A modern web-based hospital management system built with Flask, HTML, CSS, and JavaScript.

## Features

- **Admin Dashboard**: Manage patients, appointments, and billing
- **Patient Portal**: Book appointments, view medical history, and pay bills
- **Secure Authentication**: Separate login for admins and patients
- **Appointment Booking**: Real-time availability checking
- **Payment Processing**: Secure bill payment with receipt generation
- **Responsive Design**: Works on desktop and mobile devices

## Tech Stack

- **Backend**: Python Flask
- **Frontend**: HTML5, CSS3, JavaScript
- **Database**: SQLite
- **Styling**: Custom CSS with modern design

## Installation

1. Clone the repository:
```bash
git clone https://github.com/abdullafaisal123h-boop/hospital-managment-app.git
cd hospital-managment-app
```

2. Install dependencies:
```bash
pip install -r requirements.txt
```

3. Run the application:
```bash
python app.py
```

4. Open your browser and go to: `http://127.0.0.1:5000`

## Usage

### Admin Access
- Username: `admin1`
- Password: `admin123`

### Sample Patient Accounts
- **Mohammed**: `mohammed` / `mohammed123`
- **Layla**: `layla` / `layla123`
- **Omar**: `omar` / `omar123`
- **Sara**: `sara` / `sara123`

## Project Structure

```
hospital-management-app/
├── app.py                 # Flask application
├── hospital_management.db # SQLite database
├── requirements.txt       # Python dependencies
├── README.md             # This file
├── templates/            # HTML templates
│   ├── base.html
│   ├── index.html
│   ├── login.html
│   ├── signup.html
│   ├── admin_dashboard.html
│   ├── admin_patients.html
│   ├── admin_appointments.html
│   ├── admin_bills.html
│   ├── patient_dashboard.html
│   ├── patient_profile.html
│   ├── patient_appointments.html
│   ├── book_appointment.html
│   ├── patient_bills.html
│   ├── pay_bill.html
│   └── payment_receipt.html
└── static/               # CSS and JS files
    ├── style.css
    └── script.js
```

## Database Schema

The application uses SQLite with the following tables:
- `departments` - Hospital departments
- `doctors` - Medical staff information
- `patients` - Patient records
- `users` - Authentication data
- `appointments` - Scheduled appointments
- `visits` - Doctor visit records
- `billing_claims` - Billing information
- `payments` - Payment records

## Features Overview

### For Patients
- **Sign Up**: Create new patient account
- **Login**: Secure authentication
- **Profile**: View personal information
- **Appointments**: View scheduled appointments
- **Book Appointments**: Select doctor, date, and time slot
- **Bills & Payments**: View bills and make payments
- **Receipts**: Download/print payment receipts

### For Admins
- **Patient Management**: View all patients
- **Appointment Management**: View all appointments
- **Billing Management**: View and mark bills as paid
- **Dashboard**: Overview of hospital operations

## Security Features

- Session-based authentication
- Password protection
- Role-based access control
- Input validation
- SQL injection prevention

## Browser Support

- Chrome/Chromium
- Firefox
- Safari
- Edge

## Contributing

1. Fork the repository
2. Create a feature branch
3. Make your changes
4. Test thoroughly
5. Submit a pull request

## License

This project is for educational purposes. Please ensure compliance with local healthcare regulations when adapting for real-world use.
