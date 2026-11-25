"""Sends email. Without mail settings it prints the email in the terminal running Flask instead,
which is what you want while developing: sign up, then copy the code from the terminal.

To send real email, set these environment variables (same way as MYSQL_PASSWORD):
  SMTP_HOST, SMTP_PORT (default 587), SMTP_USER, SMTP_PASSWORD, MAIL_FROM
"""
import os
import smtplib
from email.message import EmailMessage

from flask import current_app


def send_email(to, subject, body):
    host = os.environ.get('SMTP_HOST')
    if not host:
        current_app.logger.warning('\n' + '=' * 60 + f'\nEMAIL (not sent, no SMTP_HOST set)\nTo: {to}\nSubject: {subject}\n\n{body}\n' + '=' * 60)
        return

    message = EmailMessage()
    message['From'] = os.environ.get('MAIL_FROM', os.environ.get('SMTP_USER', 'no-reply@oldwestbury.edu'))
    message['To'] = to
    message['Subject'] = subject
    message.set_content(body)

    with smtplib.SMTP(host, int(os.environ.get('SMTP_PORT', 587)), timeout=10) as smtp:
        smtp.starttls()
        if os.environ.get('SMTP_USER'):
            smtp.login(os.environ['SMTP_USER'], os.environ.get('SMTP_PASSWORD', ''))
        smtp.send_message(message)
