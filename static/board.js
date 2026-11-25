// Campus board: loads posts from GET /api/posts and draws them as item cards.
// Search, location, category chips, Lost/Found tabs and sort all just change the query string.

const $ = (id) => document.getElementById(id);

const filters = { q: '', building: '', category: '', type: '', sort: 'newest' };

function el(tag, className, text) {
    const node = document.createElement(tag);
    if (className) node.className = className;
    if (text !== undefined) node.textContent = text;  // textContent, never innerHTML
    return node;
}

function icon(src) {
    const img = el('img');
    img.src = src;
    img.alt = '';
    return img;
}

function shortDate(iso) {
    // Dates come as "2026-10-21"; add a time so it isn't shifted by time zones
    return new Date(iso + 'T12:00:00').toLocaleDateString('en-US', { month: 'short', day: 'numeric', year: 'numeric' });
}

function itemCard(post) {
    const isLost = post.type === 'Lost';
    const card = el('article', 'item-card');

    const photo = el('div', 'item-photo');
    if (post.image_url) {
        const img = el('img');
        img.src = post.image_url;
        img.alt = post.title;
        photo.append(img);
    } else {
        photo.append(el('span', 'item-photo-empty', 'No photo'));
    }

    const info = el('div', 'item-info');
    const location = el('p');
    location.append(icon('/static/assets/map-pin.svg'), post.building);
    const time = el('time', '', shortDate(post.date));
    time.dateTime = post.date;
    const where = el('div', 'item-location');
    where.append(location, time);

    const link = el('a', 'item-link', 'View item ');
    link.href = '/items/' + post.id;
    link.append(icon('/static/assets/arrow-up-right.svg'));

    info.append(
        el('span', 'item-status ' + (isLost ? 'status-lost' : 'status-found'),
            isLost ? 'Lost · Seeking item' : 'Found · Seeking owner'),
        el('h3', '', post.title),
        el('p', 'item-category', post.category),
        where,
        link,
    );

    card.append(photo, info);
    return card;
}

async function loadPosts() {
    const params = new URLSearchParams(filters);
    try {
        const response = await fetch('/api/posts?' + params);
        const posts = await response.json();
        if (!response.ok) throw new Error(posts.error || 'Could not load items.');

        $('itemGrid').replaceChildren(...posts.map(itemCard));
        $('boardNoticeText').textContent = posts.length
            ? `${posts.length} item${posts.length === 1 ? '' : 's'} on the board.`
            : 'Nothing matches yet. Try another search, or report an item.';
    } catch (error) {
        $('boardNoticeText').textContent = error.message;
    }
}

// Pressed-state helper for chips and tabs
function select(group, button, selectedClass) {
    for (const b of group.querySelectorAll('button')) {
        b.classList.toggle(selectedClass, b === button);
        b.setAttribute('aria-pressed', b === button);
    }
}

$('boardSearch').addEventListener('submit', (event) => {
    event.preventDefault();
    filters.q = $('searchInput').value.trim();
    loadPosts();
});

$('buildingFilter').addEventListener('change', () => {
    filters.building = $('buildingFilter').value;
    loadPosts();
});

$('sortFilter').addEventListener('change', () => {
    filters.sort = $('sortFilter').value;
    loadPosts();
});

$('categoryFilters').addEventListener('click', (event) => {
    const chip = event.target.closest('button');
    if (!chip) return;
    select($('categoryFilters'), chip, 'is-selected');
    filters.category = chip.dataset.category;
    loadPosts();
});

$('statusTabs').addEventListener('click', (event) => {
    const tab = event.target.closest('button');
    if (!tab) return;
    select($('statusTabs'), tab, 'is-active');
    filters.type = tab.dataset.type;
    loadPosts();
});

// Clearing the search box (the little x) shows everything again
$('searchInput').addEventListener('search', () => {
    filters.q = $('searchInput').value.trim();
    loadPosts();
});

loadPosts();
