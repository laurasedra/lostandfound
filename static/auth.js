// Sign in, sign up and confirming your email.
// After signing in, go back to the page that sent you here (?next=...) or the board.
// After signing up, confirm the email first (/verify), then go back.

const $ = (id) => document.getElementById(id);

function nextPage() {
    const next = new URLSearchParams(window.location.search).get('next') || '/board';
    return next.startsWith('/') && !next.startsWith('//') ? next : '/board';  // only send people to our own pages
}

// Keep ?next when switching between sign in and sign up
const next = new URLSearchParams(window.location.search).get('next');
if (next) {
    for (const link of document.querySelectorAll('.auth-switch a')) {
        link.href += '?next=' + encodeURIComponent(next);
    }
}

async function submit(form, path, body, goTo = nextPage) {
    const button = form.querySelector('button[type="submit"]');
    button.disabled = true;
    $('formError').textContent = '';

    try {
        const response = await fetch(path, {
            method: 'POST',
            credentials: 'same-origin',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify(body),
        });
        const data = await response.json().catch(() => ({}));
        if (!response.ok) throw new Error(data.error || 'Something went wrong.');
        window.location.href = goTo();
    } catch (error) {
        $('formError').textContent = error.message;
        button.disabled = false;
    }
}

if ($('signInForm')) {
    $('signInForm').addEventListener('submit', (event) => {
        event.preventDefault();
        submit($('signInForm'), '/api/login', {
            email: $('email').value.trim(),
            password: $('password').value,
        });
    });
}

if ($('signUpForm')) {
    $('signUpForm').addEventListener('submit', (event) => {
        event.preventDefault();
        submit($('signUpForm'), '/api/register', {
            email: $('email').value.trim(),
            username: $('username').value.trim(),
            password: $('password').value,
        }, () => '/verify?next=' + encodeURIComponent(nextPage()));
    });
}

if ($('verifyForm')) {
    $('verifyForm').addEventListener('submit', (event) => {
        event.preventDefault();
        submit($('verifyForm'), '/api/verify', { code: $('code').value.trim() });
    });

    $('resendCode').addEventListener('click', async () => {
        $('formError').textContent = '';
        const response = await fetch('/api/verify/resend', { method: 'POST', credentials: 'same-origin' });
        const data = await response.json().catch(() => ({}));
        $('formError').textContent = response.ok ? 'New code sent. Check your email.' : (data.error || 'Something went wrong.');
    });
}
// Forgot password: step 1 sends a code to the email, step 2 sets the new password.
if ($('forgotForm')) {
    async function sendResetCode(email) {
        const response = await fetch('/api/password/forgot', {
            method: 'POST',
            credentials: 'same-origin',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({ email }),
        });
        const data = await response.json().catch(() => ({}));
        if (!response.ok) throw new Error(data.error || 'Something went wrong.');
    }

    $('forgotForm').addEventListener('submit', async (event) => {
        event.preventDefault();
        const button = $('forgotForm').querySelector('button[type="submit"]');
        button.disabled = true;
        $('formError').textContent = '';
        try {
            await sendResetCode($('email').value.trim());
            $('sentTo').textContent = $('email').value.trim();
            $('forgotStep').hidden = true;
            $('resetStep').hidden = false;
            $('code').focus();
        } catch (error) {
            $('formError').textContent = error.message;
            button.disabled = false;
        }
    });

    $('resetForm').addEventListener('submit', (event) => {
        event.preventDefault();
        if ($('password').value !== $('confirmPassword').value) {
            $('formError').textContent = 'The two passwords don’t match.';
            return;
        }
        submit($('resetForm'), '/api/password/reset', {
            email: $('email').value.trim(),
            code: $('code').value.trim(),
            password: $('password').value,
        });
    });

    $('resendReset').addEventListener('click', async () => {
        $('formError').textContent = '';
        try {
            await sendResetCode($('email').value.trim());
            $('formError').textContent = 'New code sent. Check your email.';
        } catch (error) {
            $('formError').textContent = error.message;
        }
    });
}
