from app.services.email_service import send_email

send_email(
    to_email="reddysagar200716@gmail.com",
    subject="HRMS Email Integration Test",
    body="Congratulations! Your HRMS application is successfully connected to Brevo SMTP."
)

print("Email sent successfully!")