// Header on every page: the notification bell and the Sign out button.

(() => {
    const bell = document.getElementById('bell');

    // ---------- Sign out ----------
    for (const button of document.querySelectorAll('[data-sign-out]')) {
        button.addEventListener('click', async () => {
            await fetch('/api/logout', { method: 'POST', credentials: 'same-origin' });
            window.location.href = '/';
        });
    }

    if (!bell) return;  // signed out: no bell

    const count = document.getElementById('bellCount');
    const list = document.getElementById('bellList');

    function timeAgo(iso) {
        const minutes = Math.round((Date.now() - new Date(iso)) / 60000);
        if (minutes < 1) return 'just now';
        if (minutes < 60) return minutes + 'm ago';
        if (minutes < 60 * 24) return Math.round(minutes / 60) + 'h ago';
        return new Date(iso).toLocaleDateString('en-US', { month: 'short', day: 'numeric' });
    }

    function render(data) {
        count.hidden = data.unread === 0;
        count.textContent = data.unread > 9 ? '9+' : data.unread;

        if (!data.items.length) {
            const empty = document.createElement('p');
            empty.className = 'bell-empty';
            empty.textContent = 'Nothing yet.';
            list.replaceChildren(empty);
            return;
        }

        list.replaceChildren(...data.items.map((n) => {
            const row = document.createElement(n.link ? 'a' : 'div');
            row.className = 'bell-item' + (n.is_read ? '' : ' is-unread');
            if (n.link) row.href = n.link;

            const text = document.createElement('span');
            text.textContent = n.text;  // textContent, never innerHTML
            const when = document.createElement('small');
            when.textContent = timeAgo(n.created_at);
            row.append(text, when);

            // Clicking one marks it (and anything else pointing to the same page) read
            if (n.link) {
                row.addEventListener('click', () => {
                    navigator.sendBeacon?.('/api/notifications/read',
                        new Blob([JSON.stringify({ link: n.link })], { type: 'application/json' }));
                });
            }
            return row;
        }));
    }

    async function load() {
        try {
            const response = await fetch('/api/notifications', { credentials: 'same-origin' });
            if (response.ok) render(await response.json());
        } catch {
            // Offline or server restarting: try again on the next tick
        }
    }

    document.getElementById('bellMarkAll').addEventListener('click', async () => {
        await fetch('/api/notifications/read', { method: 'POST', credentials: 'same-origin' });
        load();
    });

    // Close the panel when clicking anywhere else
    document.addEventListener('click', (event) => {
        if (bell.open && !bell.contains(event.target)) bell.open = false;
    });

    load();
    setInterval(() => { if (!document.hidden) load(); }, 15000);
})();
