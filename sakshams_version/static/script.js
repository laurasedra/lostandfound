
const $ = (id) => document.getElementById(id);

// ===============================
// API HELPERS
// ===============================

async function api(path, options = {}) {
    const response = await fetch(path, {
        credentials: 'same-origin',
        ...options
    });

    const data = await response.json().catch(() => ({}));

    if (!response.ok) {
        throw new Error(data.error || 'Request failed');
    }

    return data;
}

const json = (method, body) => ({
    method,
    headers: {
        'Content-Type': 'application/json'
    },
    body: JSON.stringify(body)
});

function notice(id, message) {
    const target = $(id);

    if (target) {
        target.textContent = message;
    }
}

// ===============================
// AUTHENTICATION
// ===============================

async function requireAuth() {
    try {
        return await api('/api/me');
    } catch {
        window.location.href = '/';
        return null;
    }
}

// LOGOUT

if ($('logoutButton')) {
    $('logoutButton').onclick = async () => {
        try {
            await api('/api/logout', {
                method: 'POST'
            });

            window.location.href = '/';
        } catch (error) {
            alert(error.message);
        }
    };
}

// LOGIN

if ($('loginForm')) {
    $('loginForm').addEventListener('submit', async (e) => {
        e.preventDefault();

        const email = $('email').value.trim();
        const password = $('password').value;
        const button = $('loginForm').querySelector(
            'button[type="submit"]'
        );

        button.disabled = true;
        notice('notice', 'Logging in...');

        try {
            await api('/api/login', json('POST', {
                email,
                password
            }));

            window.location.href = '/explore';

        } catch (error) {
            console.error('Login failed:', error);
            notice('notice', error.message);
            button.disabled = false;
        }
    });
}

// REGISTRATION

if ($('registerForm')) {
    $('registerForm').addEventListener('submit', async (e) => {
        e.preventDefault();

        const name = $('name').value.trim();
        const email = $('email').value.trim();
        const password = $('password').value;

        const button = $('registerForm').querySelector(
            'button[type="submit"]'
        );

        button.disabled = true;
        notice('notice', 'Creating your account...');

        try {
            await api('/api/register', json('POST', {
                name,
                email,
                password
            }));

            window.location.href = '/explore';

        } catch (error) {
            console.error('Registration failed:', error);
            notice('notice', error.message);
            button.disabled = false;
        }
    });
}

// ===============================
// CREATE POST
// ===============================

if ($('postForm')) {

    requireAuth();

    $('date').value = new Date().toLocaleDateString('en-CA');

    // Photo Preview
    $('photo').onchange = () => {
        const file = $('photo').files[0];

        if (!file) return;

        if (file.size > 5 * 1024 * 1024) {
            notice(
                'postNotice',
                'Maximum photo size is 5 MB.'
            );

            $('photo').value = '';
            return;
        }

        const preview = $('preview');

        if (preview.src.startsWith('blob:')) {
            URL.revokeObjectURL(preview.src);
        }

        preview.src = URL.createObjectURL(file);
        preview.hidden = false;
        $('uploadHint').hidden = true;
    };

    // Reset Form
    $('postForm').onreset = () => {
        const preview = $('preview');

        if (preview.src.startsWith('blob:')) {
            URL.revokeObjectURL(preview.src);
        }

        preview.hidden = true;
        $('uploadHint').hidden = false;
        notice('postNotice', '');
    };

    // Submit Post
    $('postForm').onsubmit = async (e) => {
        e.preventDefault();

        const data = new FormData();

        for (const key of [
            'title',
            'category',
            'location',
            'date',
            'description'
        ]) {
            data.append(key, $(key).value);
        }

        const selectedType = document.querySelector(
            'input[name="type"]:checked'
        );

        if (!selectedType) {
            notice('postNotice', 'Select Lost or Found.');
            return;
        }

        data.append('type', selectedType.value);

        if ($('photo').files[0]) {
            data.append('photo', $('photo').files[0]);
        }

        notice('postNotice', 'Creating post...');

        try {
            await api('/api/posts', {
                method: 'POST',
                body: data
            });

            window.location.href = '/explore';

        } catch (error) {
            notice('postNotice', error.message);
        }
    };
}

// ===============================
// HTML ELEMENT HELPER
// ===============================

function element(tag, className, text) {
    const el = document.createElement(tag);

    if (className) {
        el.className = className;
    }

    if (text !== undefined) {
        el.textContent = text;
    }

    return el;
}

// ===============================
// EXPLORE POSTS
// ===============================

let me = null;

if ($('postGrid')) {

    (async () => {
        me = await requireAuth();

        if (me) {
            await loadPosts();
        }
    })();

    $('searchPosts').oninput = () => loadPosts();

    $('typeFilter').onchange = () => loadPosts();
}

async function loadPosts() {
    try {
        const params = new URLSearchParams({
            q: $('searchPosts').value,
            type: $('typeFilter').value
        });

        const posts = await api('/api/posts?' + params);

        $('postGrid').replaceChildren();

        if (!posts.length) {
            $('postGrid').append(
                element('p', 'muted', 'No posts found.')
            );
            return;
        }

        for (const p of posts) {
            const card = element('article', 'feed-card');

            // Post Image
            if (p.image_url) {
                const img = element('img', 'feed-image');

                img.src = p.image_url;
                img.alt = p.title;

                card.append(img);
            } else {
                card.append(
                    element('div', 'feed-placeholder', '📦')
                );
            }

            const content = element('div', 'feed-content');

            content.append(
                element(
                    'span',
                    'pill',
                    p.type + ' · ' + p.category
                ),
                element('h3', '', p.title),
                element(
                    'p',
                    'muted',
                    p.location + ' · ' + p.date
                ),
                element('p', '', p.description),
                element(
                    'p',
                    'small muted',
                    'Posted by ' + p.user_name +
                    ' · ' + p.status
                )
            );

            // Other User's Post
            if (p.user_id !== me.id) {

                const button = element(
                    'button',
                    'primary',
                    'Message ' + p.user_name
                );

                button.onclick = () => {
                    window.location.href =
                        '/messages?user=' + p.user_id;
                };

                content.append(button);

            } else {

                // Own Post: Update Status
                const statusButton = element(
                    'button',
                    'secondary',
                    p.status === 'open'
                        ? 'Mark resolved'
                        : 'Reopen'
                );

                statusButton.onclick = async () => {
                    try {
                        await api(
                            '/api/posts/' + p.id,
                            json('PATCH', {
                                status: p.status === 'open'
                                    ? 'resolved'
                                    : 'open'
                            })
                        );

                        await loadPosts();
                    } catch (error) {
                        alert(error.message);
                    }
                };

                // Own Post: Delete
                const deleteButton = element(
                    'button',
                    'secondary',
                    'Delete'
                );

                deleteButton.onclick = async () => {
                    if (!confirm('Delete this post?')) {
                        return;
                    }

                    try {
                        await api('/api/posts/' + p.id, {
                            method: 'DELETE'
                        });

                        await loadPosts();
                    } catch (error) {
                        alert(error.message);
                    }
                };

                content.append(
                    statusButton,
                    deleteButton
                );
            }

            card.append(content);
            $('postGrid').append(card);
        }

    } catch (error) {
        notice('exploreNotice', error.message);
    }
}

// ===============================
// DIRECT MESSAGES
// ===============================

let activeUser = null;
let conversations = [];
let poll = null;

if ($('chatList')) {

    (async () => {
        me = await requireAuth();

        if (!me) return;

        await loadConversations();

        const requested = Number(
            new URLSearchParams(
                window.location.search
            ).get('user')
        );

        if (requested && requested !== me.id) {

            try {
                const users = await api('/api/users');

                const user = users.find(
                    (u) => u.id === requested
                );

                if (user) {
                    await selectUser(user);
                }
            } catch (error) {
                notice('messageNotice', error.message);
            }

        } else if (conversations.length) {
            await selectUser(conversations[0]);
        }

        // Refresh messages every 4 seconds
        poll = setInterval(async () => {
            if (!document.hidden) {
                await loadConversations();

                if (activeUser) {
                    await loadMessages();
                }
            }
        }, 4000);

    })();

    $('searchChats').oninput = renderConversations;

    $('newChatButton').onclick = startNewChat;

    $('messageForm').onsubmit = sendMessage;
}

// ===============================
// LOAD CONVERSATIONS
// ===============================

async function loadConversations() {
    try {
        conversations = await api('/api/conversations');
        renderConversations();

    } catch (error) {
        notice('messageNotice', error.message);
    }
}

// ===============================
// DISPLAY CONVERSATIONS
// ===============================

function renderConversations() {
    const query = $('searchChats').value.toLowerCase();

    $('chatList').replaceChildren();

    const filtered = conversations.filter((c) =>
        c.name.toLowerCase().includes(query)
    );

    for (const c of filtered) {
        const button = element(
            'button',
            'chat-item' +
            (activeUser?.id === c.user_id
                ? ' selected'
                : '')
        );

        const avatar = element(
            'div',
            'avatar',
            c.name.slice(0, 2).toUpperCase()
        );

        const details = element('div', 'details');

        details.append(
            element('strong', '', c.name),
            element('span', '', c.last_message)
        );

        button.append(avatar, details);

        button.onclick = () => selectUser({
            id: c.user_id,
            name: c.name
        });

        $('chatList').append(button);
    }
}

// ===============================
// SELECT CHAT USER
// ===============================

async function selectUser(user) {
    activeUser = {
        id: user.user_id ?? user.id,
        name: user.name
    };

    $('chatName').textContent = activeUser.name;

    $('chatAvatar').textContent =
        activeUser.name.slice(0, 2).toUpperCase();

    renderConversations();

    await loadMessages();
}

// ===============================
// LOAD MESSAGES
// ===============================

async function loadMessages() {
    if (!activeUser) return;

    const selectedId = activeUser.id;

    try {
        const messages = await api(
            '/api/messages/' + selectedId
        );

        if (activeUser?.id !== selectedId) return;

        const box = $('chatMessages');

        const atBottom =
            box.scrollHeight -
            box.scrollTop -
            box.clientHeight < 90;

        box.replaceChildren();

        for (const message of messages) {
            const bubble = element(
                'div',
                'bubble' +
                (message.sender_id === me.id
                    ? ' mine'
                    : ''),
                message.body
            );

            box.append(bubble);
        }

        if (atBottom || !box.dataset.loaded) {
            box.scrollTop = box.scrollHeight;
        }

        box.dataset.loaded = 'yes';

    } catch (error) {
        notice('messageNotice', error.message);
    }
}

// ===============================
// SEND MESSAGE
// ===============================

async function sendMessage(e) {
    e.preventDefault();

    if (!activeUser) {
        notice(
            'messageNotice',
            'Select a recipient first.'
        );
        return;
    }

    const body = $('messageInput').value.trim();

    if (!body) return;

    try {
        await api('/api/messages', json('POST', {
            recipient_id: activeUser.id,
            body
        }));

        $('messageInput').value = '';

        notice('messageNotice', '');

        await loadConversations();
        await loadMessages();

        $('chatMessages').scrollTop =
            $('chatMessages').scrollHeight;

    } catch (error) {
        notice('messageNotice', error.message);
    }
}

// ===============================
// START NEW CHAT
// ===============================

async function startNewChat() {
    const query = prompt(
        'Search for a user by name or email:'
    );

    if (query === null) return;

    try {
        const users = await api(
            '/api/users?q=' + encodeURIComponent(query)
        );

        if (!users.length) {
            notice(
                'messageNotice',
                'No users found.'
            );
            return;
        }

        let chosen;

        if (users.length === 1) {
            chosen = users[0];
        } else {
            const options = users.map(
                (user, index) =>
                    index + ': ' +
                    user.name +
                    ' (' + user.email + ')'
            ).join('\n');

            const selection = prompt(
                'Choose a user:\n' + options
            );

            if (selection === null) return;

            chosen = users[Number(selection)];
        }

        if (chosen) {
            await selectUser(chosen);
        }

    } catch (error) {
        notice('messageNotice', error.message);
    }
}
