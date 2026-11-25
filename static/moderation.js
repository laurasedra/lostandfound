// Moderation page: list reports, read the chats about a post, remove posts, ban authors, close reports.
// Talks to /api/moderation/* (moderators only).

const $ = (id) => document.getElementById(id);

let status = 'open';  // which tab is showing

function el(tag, className, text) {
    const node = document.createElement(tag);
    if (className) node.className = className;
    if (text !== undefined) node.textContent = text;  // textContent, never innerHTML
    return node;
}

function button(label, className, onClick) {
    const b = el('button', 'button ' + className, label);
    b.type = 'button';
    b.addEventListener('click', onClick);
    return b;
}

function when(iso) {
    return new Date(iso).toLocaleString('en-US', {
        month: 'short', day: 'numeric', year: 'numeric', hour: 'numeric', minute: '2-digit',
    });
}

async function api(path, body) {
    const options = { credentials: 'same-origin' };
    if (body !== undefined) {
        options.method = 'POST';
        options.headers = { 'Content-Type': 'application/json' };
        options.body = JSON.stringify(body);
    }
    const response = await fetch(path, options);
    const data = await response.json().catch(() => ({}));
    if (!response.ok) throw new Error(data.error || 'Something went wrong.');
    return data;
}

// ---------- One report card ----------

function reportCard(report) {
    const card = el('article', 'panel report-card');
    const post = report.post;
    const author = report.author;

    // Left: the post
    const postBox = el('a', 'report-post-preview');
    postBox.href = '/items/' + post.id;
    if (post.image_url) {
        const img = el('img');
        img.src = post.image_url;
        img.alt = post.title;
        postBox.append(img);
    } else {
        postBox.append(el('span', 'report-post-noimg', post.type));
    }
    const postText = el('span', 'report-post-text');
    postText.append(el('strong', '', post.title), el('span', '', `${post.type} · ${post.building} · ${post.status}`));
    postBox.append(postText);

    // Right: the report
    const body = el('div', 'report-body');
    const meta = el('p', 'report-meta', `Reported by @${report.reporter_username} · ${when(report.created_at)}`);
    const reason = el('p', 'report-reason', report.reason);
    body.append(meta, reason);
    if (report.evidence) {
        const evidence = el('blockquote', 'report-evidence', report.evidence);
        body.append(evidence);
    }

    const authorLine = el('p', 'report-meta', `Posted by @${author.username}`);
    if (author.is_banned) authorLine.append(el('span', 'item-status status-removed', `Banned: ${author.ban_reason}`));
    body.append(authorLine);

    const error = el('p', 'form-error');
    const logs = el('div', 'chat-logs');
    logs.hidden = true;

    // Actions
    const actions = el('div', 'report-actions');

    const viewChats = button('View chats', 'button-outline', async () => {
        if (!logs.hidden) { logs.hidden = true; viewChats.textContent = 'View chats'; return; }
        try {
            renderLogs(logs, await api(`/api/moderation/posts/${post.id}/conversations`));
            logs.hidden = false;
            viewChats.textContent = 'Hide chats';
        } catch (e) { error.textContent = e.message; }
    });
    actions.append(viewChats);

    if (report.status === 'open') {
        if (post.status !== 'removed') {
            actions.append(button('Remove post', 'button-outline', async () => {
                if (!confirm(`Take “${post.title}” off the board?`)) return;
                try { await api(`/api/moderation/posts/${post.id}/remove`, {}); load(); }
                catch (e) { error.textContent = e.message; }
            }));
        }

        if (!author.is_banned) {
            // Ban asks for a short reason (UC-10) in a small inline form
            const banForm = el('form', 'ban-form');
            banForm.hidden = true;
            const banReason = el('input');
            banReason.placeholder = 'Reason for the ban';
            banReason.maxLength = 255;
            banReason.required = true;
            const banConfirm = el('button', 'button button-primary', 'Confirm ban');
            banConfirm.type = 'submit';
            banForm.append(banReason, banConfirm);
            banForm.addEventListener('submit', async (event) => {
                event.preventDefault();
                try {
                    await api(`/api/moderation/users/${author.id}/ban`, { reason: banReason.value.trim() });
                    load();
                } catch (e) { error.textContent = e.message; }
            });

            actions.append(button(`Ban @${author.username}`, 'button-outline', () => {
                banForm.hidden = !banForm.hidden;
                if (!banForm.hidden) banReason.focus();
            }));
            body.append(banForm);
        }

        actions.append(
            button('Dismiss', 'button-outline', () => close(report.id, 'dismissed', error)),
            button('Mark resolved', 'button-primary', () => close(report.id, 'resolved', error)),
        );
    } else {
        actions.append(el('span', 'item-status ' + (report.status === 'resolved' ? 'status-found' : 'status-lost'),
            report.status === 'resolved' ? 'Resolved' : 'Dismissed'));
    }

    body.append(actions, error, logs);
    card.append(postBox, body);
    return card;
}

function renderLogs(box, conversations) {
    if (!conversations.length) {
        box.replaceChildren(el('p', 'report-meta', 'Nobody has messaged about this post.'));
        return;
    }
    box.replaceChildren(...conversations.map((c) => {
        const section = el('section', 'chat-log');
        section.append(el('h3', '', `Conversation with @${c.responder_username}`));
        for (const m of c.messages) {
            const line = el('p', 'chat-log-line');
            line.append(el('strong', '', '@' + m.username + ' '), m.body, el('small', '', ' · ' + when(m.created_at)));
            section.append(line);
        }
        return section;
    }));
}

async function close(reportId, newStatus, error) {
    try {
        await api(`/api/moderation/reports/${reportId}/close`, { status: newStatus });
        load();
    } catch (e) { error.textContent = e.message; }
}

// ---------- List + tabs ----------

async function load() {
    try {
        const reports = await api('/api/moderation/reports?status=' + status);
        $('reportList').replaceChildren(...reports.map(reportCard));
        const label = { open: 'open', resolved: 'resolved', dismissed: 'dismissed' }[status];
        $('modNotice').textContent = reports.length
            ? `${reports.length} ${label} report${reports.length === 1 ? '' : 's'}.`
            : `No ${label} reports.`;
    } catch (e) {
        $('modNotice').textContent = e.message;
    }
}

$('modTabs').addEventListener('click', (event) => {
    const tab = event.target.closest('button');
    if (!tab) return;
    for (const b of $('modTabs').querySelectorAll('button')) {
        b.classList.toggle('is-active', b === tab);
        b.setAttribute('aria-pressed', b === tab);
    }
    status = tab.dataset.status;
    load();
});

load();
