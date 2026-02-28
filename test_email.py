import smtplib
import configparser
from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart

print("Starting email test...")

# Read config
config = configparser.ConfigParser()
config.read('config.ini')

smtp_server = config['EMAIL']['smtp_server']
smtp_port = int(config['EMAIL']['smtp_port'])
sender = config['EMAIL']['sender_email']
password = config['EMAIL']['sender_password']
receiver = config['EMAIL']['receiver_email']

print(f"Sending from: {sender}")
print(f"Sending to: {receiver}")

# Create email
message = MIMEMultipart()
message['Subject'] = "Test Email from Python"
message['From'] = sender
message['To'] = receiver

body = "If you receive this, your Python email setup is working perfectly!"
message.attach(MIMEText(body, 'plain'))

try:
    # Connect to Gmail
    print("Connecting to Gmail...")
    server = smtplib.SMTP(smtp_server, smtp_port)
    server.starttls()
    
    print("Logging in...")
    server.login(sender, password)
    
    print("Sending email...")
    server.sendmail(sender, receiver, message.as_string())
    server.quit()
    
    print("✓ Email sent successfully!")
    print("Check your Gmail inbox (might take 30 seconds)")
    
except Exception as e:
    print(f"✗ Error: {e}")