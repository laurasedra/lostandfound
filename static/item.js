// Item page: the "I found your item!" / "I think this is mine!" button, and "Report post".
// The button opens a private conversation with the poster, then goes to Messages.

const startChat = document.getElementById('startChat');

if (startChat) {
    startChat.addEventListener('click', async () => {
        const postId = startChat.dataset.postId;
        const note = document.getElementById('startChatNote');
        startChat.disabled = true;

        try {
            const response = await fetch(`/api/posts/${postId}/conversations`, {
                method: 'POST',
                credentials: 'same-origin',
            });

            // Not signed in: send them to sign in, then back here.
            if (response.status === 401) {
                window.location.href = '/sign-in?next=' + encodeURIComponent(window.location.pathname);
                return;
            }

            const data = await response.json();

            // Signed in but hasn't confirmed their campus email yet
            if (data.code === 'unverified') {
                window.location.href = '/verify?next=' + encodeURIComponent(window.location.pathname);
                return;
            }
            if (!response.ok) throw new Error(data.error || 'Something went wrong.');

            window.location.href = '/messages?c=' + data.id;
        } catch (error) {
            note.textContent = error.message;
            startChat.disabled = false;
        }
    });
}

// ---------- Report post ----------

const reportForm = document.getElementById('reportPostForm');

if (reportForm) {
    reportForm.addEventListener('submit', async (event) => {
        event.preventDefault();
        const error = document.getElementById('reportError');
        const button = reportForm.querySelector('button');
        button.disabled = true;
        error.textContent = '';

        try {
            const response = await fetch(`/api/posts/${reportForm.dataset.postId}/report`, {
                method: 'POST',
                credentials: 'same-origin',
                headers: { 'Content-Type': 'application/json' },
                body: JSON.stringify({
                    reason: document.getElementById('reportReason').value.trim(),
                    evidence: document.getElementById('reportEvidence').value.trim(),
                }),
            });
            const data = await response.json().catch(() => ({}));
            if (!response.ok) throw new Error(data.error || 'Something went wrong.');

            const thanks = document.createElement('p');
            thanks.className = 'report-post-done';
            thanks.textContent = 'Thanks. A moderator will review this post.';
            reportForm.replaceWith(thanks);
        } catch (e) {
            error.textContent = e.message;
            button.disabled = false;
        }
    });
}