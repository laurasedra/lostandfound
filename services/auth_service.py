"""Accounts: register, sign in (with lockout after repeated failures), look up users."""
import os
import re
import secrets
from datetime import datetime, timedelta
from typing import Optional

from werkzeug.security import check_password_hash, generate_password_hash

from db import execute, query
from models import User
from services.interfaces import IAuthService, ServiceError
from services.mailer import send_email

# Only campus emails can register. Set ALLOWED_EMAIL_DOMAIN to an empty value to allow any email while testing.
EMAIL_DOMAIN = os.environ.get('ALLOWED_EMAIL_DOMAIN', 'oldwestbury.edu').lower()
USERNAME_RE = re.compile(r'^[a-z0-9_.]{3,30}$')

MAX_FAILED_LOGINS = 5     # wrong passwords in a row before the account is locked
LOCK_MINUTES = 15

CODE_MINUTES = 15         # how long an emailed code works
RESEND_SECONDS = 60       # wait this long before sending another code
MAX_CODE_ATTEMPTS = 5     # wrong codes before they have to ask for a new one


class AuthService(IAuthService):

    def register(self, username, email, password):
        username = str(username).strip().lstrip('@').lower()
        email = str(email).strip().lower()
        password = str(password)

        if not USERNAME_RE.match(username):
            raise ServiceError('Usernames are 3–30 characters: letters, numbers, dots and underscores.')
        if '@' not in email or len(email) > 255:
            raise ServiceError('Enter a valid email.')
        if EMAIL_DOMAIN and not email.endswith('@' + EMAIL_DOMAIN):
            raise ServiceError(f'Use your @{EMAIL_DOMAIN} email.')
        if len(password) < 8:
            raise ServiceError('Passwords need at least 8 characters.')
        if query('SELECT id FROM users WHERE email = %s', (email,), one=True):
            raise ServiceError('That email is already registered.', 409)
        if query('SELECT id FROM users WHERE username = %s', (username,), one=True):
            raise ServiceError('That username is taken.', 409)

        user_id = execute('INSERT INTO users (username, email, password_hash) VALUES (%s, %s, %s)',
                          (username, email, generate_password_hash(password)))
        user = self.get_user(user_id)
        self.send_verification_code(user)
        return user

    def login(self, email, password):
        email = str(email).strip().lower()
        row = query('SELECT * FROM users WHERE email = %s', (email,), one=True)
        if not row:
            raise ServiceError('Invalid email or password.', 401)

        user = User.from_row(row)
        if user.is_banned:
            raise ServiceError('This account has been banned.', 403)
        if user.is_locked():
            minutes = max(1, round((user.locked_until - datetime.now()).total_seconds() / 60))
            raise ServiceError(f'Too many wrong passwords. Try again in {minutes} minute{"s" if minutes != 1 else ""}.', 429)

        if not check_password_hash(row['password_hash'], str(password)):
            failed = user.failed_logins + 1
            if failed >= MAX_FAILED_LOGINS:
                execute('UPDATE users SET failed_logins = 0, locked_until = %s WHERE id = %s',
                        (datetime.now() + timedelta(minutes=LOCK_MINUTES), user.id))
                raise ServiceError(f'Too many wrong passwords. Try again in {LOCK_MINUTES} minutes.', 429)
            execute('UPDATE users SET failed_logins = %s WHERE id = %s', (failed, user.id))
            raise ServiceError('Invalid email or password.', 401)

        if user.failed_logins or user.locked_until:
            execute('UPDATE users SET failed_logins = 0, locked_until = NULL WHERE id = %s', (user.id,))
        return self.get_user(user.id)

    def get_user(self, user_id) -> Optional[User]:
        row = query('SELECT * FROM users WHERE id = %s', (user_id,), one=True)
        return User.from_row(row) if row else None

    def send_verification_code(self, user):
        if user.is_verified:
            raise ServiceError('Your email is already verified.')
        row = query('SELECT verify_code_sent FROM users WHERE id = %s', (user.id,), one=True)
        if row['verify_code_sent'] and datetime.now() - row['verify_code_sent'] < timedelta(seconds=RESEND_SECONDS):
            raise ServiceError('We just sent a code. Wait a minute before asking for another.', 429)

        code = f'{secrets.randbelow(1_000_000):06d}'
        execute('UPDATE users SET verify_code_hash = %s, verify_code_sent = %s, verify_attempts = 0 WHERE id = %s',
                (generate_password_hash(code), datetime.now(), user.id))
        send_email(user.email, 'Your Old Westbury lost & found code',
                   f'Hi @{user.username},\n\nYour confirmation code is {code}\n\n'
                   f'It works for {CODE_MINUTES} minutes. If you didn\'t sign up, you can ignore this email.')

    def verify_email(self, user, code):
        if user.is_verified:
            return user
        row = query('SELECT verify_code_hash, verify_code_sent, verify_attempts FROM users WHERE id = %s',
                    (user.id,), one=True)
        expired = not row['verify_code_sent'] or datetime.now() - row['verify_code_sent'] > timedelta(minutes=CODE_MINUTES)
        if not row['verify_code_hash'] or expired or row['verify_attempts'] >= MAX_CODE_ATTEMPTS:
            raise ServiceError('That code has expired. Send yourself a new one.', 400, code='code_expired')

        if not check_password_hash(row['verify_code_hash'], str(code).strip()):
            execute('UPDATE users SET verify_attempts = verify_attempts + 1 WHERE id = %s', (user.id,))
            raise ServiceError("That code doesn't match. Check the email and try again.")

        execute('UPDATE users SET is_verified = TRUE, verify_code_hash = NULL, verify_attempts = 0 WHERE id = %s',
                (user.id,))
        return self.get_user(user.id)

    # ---------- Forgot password ----------

    def request_password_reset(self, email):
        email = str(email).strip().lower()
        row = query('SELECT * FROM users WHERE email = %s', (email,), one=True)
        if not row:
            return  # same answer as a real account, so nobody can check who has signed up
        user = User.from_row(row)
        if user.is_banned:
            return

        last = query('SELECT sent_at FROM password_resets WHERE user_id = %s', (user.id,), one=True)
        if last and datetime.now() - last['sent_at'] < timedelta(seconds=RESEND_SECONDS):
            raise ServiceError('We just sent a code. Wait a minute before asking for another.', 429)

        code = f'{secrets.randbelow(1_000_000):06d}'
        execute('DELETE FROM password_resets WHERE user_id = %s', (user.id,))
        execute('INSERT INTO password_resets (user_id, code_hash, sent_at) VALUES (%s, %s, %s)',
                (user.id, generate_password_hash(code), datetime.now()))
        send_email(user.email, 'Reset your Old Westbury lost & found password',
                   f'Hi @{user.username},\n\nYour password reset code is {code}\n\n'
                   f'It works for {CODE_MINUTES} minutes. If you didn\'t ask to reset your password, '
                   f'you can ignore this email. Your password won\'t change.')

    def reset_password(self, email, code, new_password):
        email = str(email).strip().lower()
        new_password = str(new_password)
        if len(new_password) < 8:
            raise ServiceError('Passwords need at least 8 characters.')

        expired = ServiceError('That code has expired. Send yourself a new one.', 400, code='code_expired')
        row = query('SELECT * FROM users WHERE email = %s', (email,), one=True)
        reset = row and query('SELECT * FROM password_resets WHERE user_id = %s', (row['id'],), one=True)
        if not reset:
            raise expired
        if (datetime.now() - reset['sent_at'] > timedelta(minutes=CODE_MINUTES)
                or reset['attempts'] >= MAX_CODE_ATTEMPTS):
            execute('DELETE FROM password_resets WHERE user_id = %s', (row['id'],))
            raise expired

        if not check_password_hash(reset['code_hash'], str(code).strip()):
            execute('UPDATE password_resets SET attempts = attempts + 1 WHERE user_id = %s', (row['id'],))
            raise ServiceError("That code doesn't match. Check the email and try again.")

        # The code proves they own the email, so this also confirms it and clears any lockout.
        execute('UPDATE users SET password_hash = %s, failed_logins = 0, locked_until = NULL, is_verified = TRUE '
                'WHERE id = %s', (generate_password_hash(new_password), row['id']))
        execute('DELETE FROM password_resets WHERE user_id = %s', (row['id'],))
        return self.get_user(row['id'])