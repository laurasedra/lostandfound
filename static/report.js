// Report an item: sends the form (with optional photo) to POST /api/posts, then opens the new item page.

const $ = (id) => document.getElementById(id);
const form = $('reportForm');

// You have to be signed in, with a confirmed campus email, to post
const here = encodeURIComponent('/report' + window.location.search);
fetch('/api/me', { credentials: 'same-origin' }).then(async (response) => {
    if (response.status === 401) {
        window.location.href = '/sign-in?next=' + here;
    } else if (response.ok && !(await response.json()).is_verified) {
        window.location.href = '/verify?next=' + here;
    }
});

// Default the date to today
$('date').value = new Date().toLocaleDateString('en-CA');

// Pre-select Lost or Found if the link said so (/report?type=Found)
const requestedType = new URLSearchParams(window.location.search).get('type');
if (requestedType === 'Found') form.querySelector('input[value="Found"]').checked = true;

// Wording changes with Lost vs Found
function updateWording() {
    const lost = form.querySelector('input[name="type"]:checked').value === 'Lost';
    $('typeHint').textContent = lost ? 'Lost an item? Tell us where you last saw it.'
                                     : 'Found something? Tell us where you found it.';
    $('buildingLabel').textContent = lost ? 'Last seen on campus' : 'Found on campus';
    $('dateLabel').textContent = lost ? 'Date lost' : 'Date found';
    $('submitButton').textContent = lost ? 'Submit lost item report' : 'Submit found item report';
    $('dropOffField').hidden = lost;
    if (lost) $('dropOff').value = '';
}
form.addEventListener('change', (event) => {
    if (event.target.name === 'type') updateWording();
});
updateWording();

// Photo preview
$('photo').addEventListener('change', () => {
    const file = $('photo').files[0];
    $('formError').textContent = '';
    if (!file) return;
    if (file.size > 5 * 1024 * 1024) {
        $('formError').textContent = 'Photos can be up to 5 MB.';
        $('photo').value = '';
        return;
    }
    const preview = $('photoPreview');
    if (preview.src.startsWith('blob:')) URL.revokeObjectURL(preview.src);
    preview.src = URL.createObjectURL(file);
    preview.hidden = false;
    $('uploadHint').hidden = true;
});

form.addEventListener('submit', async (event) => {
    event.preventDefault();
    const button = $('submitButton');
    button.disabled = true;
    $('formError').textContent = '';

    try {
        const response = await fetch('/api/posts', {
            method: 'POST',
            credentials: 'same-origin',
            body: new FormData(form),  // sends every field plus the photo
        });
        const data = await response.json().catch(() => ({}));
        if (response.status === 401) {
            window.location.href = '/sign-in?next=/report';
            return;
        }
        if (data.code === 'unverified') {
            window.location.href = '/verify?next=/report';
            return;
        }
        if (!response.ok) throw new Error(data.error || 'Something went wrong.');
        window.location.href = '/items/' + data.id;
    } catch (error) {
        $('formError').textContent = error.message;
        button.disabled = false;
    }
});