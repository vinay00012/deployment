import smtplib, ssl

smtp_server = "smtp.gmail.com"
port = 465  # For SSL
sender_email = "test4420v@gmail.com"
password = "usotjshmvohgoarq"  # 16-char app password

context = ssl.create_default_context()
with smtplib.SMTP_SSL(smtp_server, port, context=context) as server:
    server.login(sender_email, password)
    print("Login successful!")
