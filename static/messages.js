// Messages page: conversation list, chat thread, sending, live updates and confirming a return.
// Talks to: /api/me, /api/conversations, /api/conversations/<id>/messages, /api/conversations/<id>/confirm,
//           /api/conversations/<id>/meet, /api/conversations/<id>/drop, /api/drop-off-locations

const $ = (id) => document.getElementById(id);

let me = null;               // signed-in user
let conversations = [];      // from GET /api/conversations
let active = null;           // the open conversation
let lastMessageId = 0;       // newest message shown, so polling only asks for new ones
let lastStamp = null;        // time of the last message shown, for date stamps
let dropOffs = [];           // approved drop-off points, from GET /api/drop-off-locations

// ---------- Small helpers ----------

async function api(path, options = {}) {
    const response = await fetch(path, { credentials: 'same-origin', ...options });
    if (response.status === 401) {
        window.location.href = '/sign-in?next=' + encodeURIComponent('/messages' + window.location.search);
        throw new Error('Please sign in.');
    }
    const data = await response.json().catch(() => ({}));
    if (data.code === 'unverified') {
        window.location.href = '/verify?next=' + encodeURIComponent('/messages' + window.location.search);
        throw new Error(data.error);
    }
    if (!response.ok) throw new Error(data.error || 'Something went wrong.');
    return data;
}

function el(tag, className, text) {
    const node = document.createElement(tag);
    if (className) node.className = className;
    if (text !== undefined) node.textContent = text;  // textContent, never innerHTML, so messages can't inject HTML
    return node;
}

const initials = (username) => username.slice(0, 2).toUpperCase();

function shortDate(iso) {
    // Dates come as "2026-10-21"; add a time so it isn't shifted a day by time zones
    return new Date(iso + 'T12:00:00').toLocaleDateString('en-US', { month: 'short', day: 'numeric', year: 'numeric' });
}

function stamp(iso) {
    return new Date(iso).toLocaleString('en-US', {
        month: 'short', day: 'numeric', year: 'numeric', hour: 'numeric', minute: '2-digit',
    });
}

function showError(message) {
    $('chatError').textContent = message || '';
}

// ---------- Conversation list ----------

function renderConversationList() {
    const list = $('conversationList');
    list.replaceChildren();
    $('conversationCount').textContent = conversations.length;

    if (!conversations.length) {
        list.append(el('p', 'inbox-empty', 'No conversations yet.'));
        return;
    }

    for (const c of conversations) {
        const row = el('button', 'conversation' + (active?.id === c.id ? ' is-selected' : ''));
        row.type = 'button';

        const text = el('span', 'conversation-text');
        text.append(
            el('strong', '', '@' + c.other_username),
            el('span', '', c.post.title + (c.post.status === 'resolved' ? ' · Returned' : '')),
        );

        row.append(el('span', 'avatar', initials(c.other_username)), text);
        row.addEventListener('click', () => openConversation(c.id));
        list.append(row);
    }
}

async function loadConversations() {
    conversations = await api('/api/conversations');
    renderConversationList();
}

// ---------- The open conversation ----------

// The small item card shown inside the first message, like in the mockup
function itemCard(post) {
    const card = el('a', 'chat-item-card');
    card.href = '/items/' + post.id;

    if (post.image_url) {
        const img = el('img');
        img.src = post.image_url;
        img.alt = post.title;
        card.append(img);
    } else {
        card.append(el('span', 'chat-item-card-placeholder', post.type));
    }

    const info = el('span', 'chat-item-card-info');
    const isLost = post.type === 'Lost';
    info.append(
        el('span', 'item-status ' + (isLost ? 'status-lost' : 'status-found'),
            isLost ? 'Lost · Seeking item' : 'Found · Seeking owner'),
        el('strong', '', post.title),
        el('span', '', post.building + ' · ' + shortDate(post.date)),
    );
    card.append(info);
    return card;
}

function addMessages(messages) {
    const thread = $('chatThread');
    const nearBottom = thread.scrollHeight - thread.scrollTop - thread.clientHeight < 120;

    for (const m of messages) {
        if (m.id <= lastMessageId) continue;  // already on screen

        // Date stamp when it's the first message or more than an hour since the last one
        const time = new Date(m.created_at);
        if (!lastStamp || time - lastStamp > 60 * 60 * 1000) {
            thread.append(el('p', 'chat-stamp', stamp(m.created_at)));
        }
        lastStamp = time;

        const mine = m.sender_id === me.id;
        const row = el('div', 'bubble-row' + (mine ? ' mine' : ''));
        if (!mine) row.append(el('span', 'avatar avatar-small', initials(active.other_username)));

        const bubble = el('div', 'bubble');
        bubble.append(el('p', '', m.body));
        if (lastMessageId === 0) bubble.append(itemCard(active.post));  // first message carries the item
        bubble.classList.toggle('has-card', lastMessageId === 0);
        row.append(bubble);
        thread.append(row);

        lastMessageId = m.id;
    }

    if (nearBottom || messages.length) thread.scrollTop = thread.scrollHeight;
}

function renderChatHeader() {
    $('chatName').textContent = '@' + active.other_username;
    $('chatAvatar').textContent = initials(active.other_username);
    $('chatPostLink').textContent = 'About: ' + active.post.title;
    $('chatPostLink').href = '/items/' + active.post.id;
}

function renderHandoff() {
    const bar = $('handoffBar');
    bar.hidden = active.post.status === 'resolved';
    if (bar.hidden) return;

    const dropOff = dropOffs.find((d) => d.id === active.drop_off_id);
    if (dropOff) {
        $('handoffText').textContent = `Drop-off: ${dropOff.name} (${dropOff.building}) · ${dropOff.hours}`;
    } else if (active.meeting_place) {
        $('handoffText').textContent = `Meetup: ${active.meeting_place} · ${stamp(active.meeting_time)}`;
    } else {
        $('handoffText').textContent = 'No handoff planned yet.';
    }
}

function showHandoffForm(form) {
    $('meetForm').hidden = form !== 'meet';
    $('dropForm').hidden = form !== 'drop';
}

function renderConfirmBar() {
    renderHandoff();
    const bar = $('confirmBar');
    const button = $('confirmButton');
    const them = '@' + active.other_username;
    bar.hidden = false;
    button.hidden = false;

    if (active.post.status === 'resolved') {
        $('confirmText').textContent = 'Item returned. This post is closed.';
        button.hidden = true;
        bar.classList.add('is-done');
        return;
    }
    bar.classList.remove('is-done');

    if (active.me_confirmed) {
        $('confirmText').textContent = `You confirmed the return. Waiting for ${them} to confirm.`;
        button.hidden = true;
    } else if (active.them_confirmed) {
        $('confirmText').textContent = `${them} confirmed the item was returned. Do you agree?`;
    } else {
        $('confirmText').textContent = 'Once the item is back with its owner, you both confirm the return.';
    }
}

async function openConversation(id) {
    showError('');
    try {
        const data = await api(`/api/conversations/${id}/messages`);
        active = data.conversation;
        lastMessageId = 0;
        lastStamp = null;

        history.replaceState(null, '', '/messages?c=' + id);
        $('inbox').classList.add('has-chat');
        $('chatThread').replaceChildren();
        $('messageInput').disabled = false;
        $('composer').querySelector('button').disabled = false;

        renderChatHeader();
        showHandoffForm(null);
        renderConfirmBar();
        renderConversationList();
        addMessages(data.messages);
        $('messageInput').focus();
    } catch (error) {
        showError(error.message);
    }
}

function closeConversation() {
    active = null;
    history.replaceState(null, '', '/messages');
    $('inbox').classList.remove('has-chat');
    renderConversationList();
}

// ---------- Sending, confirming, live updates ----------

$('composer').addEventListener('submit', async (event) => {
    event.preventDefault();
    const input = $('messageInput');
    const body = input.value.trim();
    if (!active || !body) return;

    input.value = '';
    try {
        const message = await api(`/api/conversations/${active.id}/messages`, {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({ body }),
        });
        addMessages([message]);
        showError('');
        loadConversations();
    } catch (error) {
        input.value = body;  // give them their text back
        showError(error.message);
    }
});

$('confirmButton').addEventListener('click', async () => {
    if (!active) return;
    try {
        active = await api(`/api/conversations/${active.id}/confirm`, { method: 'POST' });
        renderConfirmBar();
        loadConversations();
    } catch (error) {
        showError(error.message);
    }
});

$('chatBack').addEventListener('click', closeConversation);

// ---------- Planning the handoff ----------

$('meetButton').addEventListener('click', () => {
    // Can't plan a meetup in the past
    const now = new Date(Date.now() - new Date().getTimezoneOffset() * 60000).toISOString().slice(0, 16);
    $('meetTime').min = now;
    showHandoffForm('meet');
    $('meetPlace').focus();
});

$('dropButton').addEventListener('click', () => {
    $('dropSelect').replaceChildren(...dropOffs.map((d) => {
        const option = el('option', '', `${d.name} · ${d.hours}`);
        option.value = d.id;
        return option;
    }));
    showHandoffForm('drop');
});

for (const cancel of document.querySelectorAll('[data-cancel]')) {
    cancel.addEventListener('click', () => showHandoffForm(null));
}

async function saveHandoff(path, body) {
    try {
        await api(`/api/conversations/${active.id}/${path}`, {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify(body),
        });
        showHandoffForm(null);
        showError('');
        await openConversation(active.id);  // reload: the plan is also posted in the chat
    } catch (error) {
        showError(error.message);
    }
}

$('meetForm').addEventListener('submit', (event) => {
    event.preventDefault();
    saveHandoff('meet', { time: $('meetTime').value, place: $('meetPlace').value.trim() });
});

$('dropForm').addEventListener('submit', (event) => {
    event.preventDefault();
    saveHandoff('drop', { drop_off_id: Number($('dropSelect').value) });
});

// Check for new messages every 4 seconds while the tab is visible
setInterval(async () => {
    if (document.hidden || !me) return;
    try {
        await loadConversations();
        if (active) {
            const data = await api(`/api/conversations/${active.id}/messages?after=${lastMessageId}`);
            active = data.conversation;
            renderConfirmBar();
            addMessages(data.messages);
        }
    } catch (error) {
        showError(error.message);
    }
}, 4000);

// ---------- Start ----------

(async () => {
    try {
        me = await api('/api/me');
        dropOffs = await api('/api/drop-off-locations');
        await loadConversations();

        const requested = Number(new URLSearchParams(window.location.search).get('c'));
        if (requested) {
            await openConversation(requested);
        } else if (conversations.length && window.innerWidth > 700) {
            await openConversation(conversations[0].id);  // on desktop, open the latest one
        }
    } catch (error) {
        showError(error.message);
    }
})();