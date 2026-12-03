"""Sample data for testing and demos.

    flask --app app seed            fill an empty database
    flask --app app seed --reset    delete ALL rows first, then fill it again

schema.sql only creates the tables. This command adds the sample accounts, posts,
conversations, messages and reports, and copies sample photos from seed_images/ into
static/uploads/. Never run it on the real, deployed database.

The sample data follows the app's own rules: a conversation is between a post's author and
one other user, only those two send messages, meetups and drop-offs are planned by the two
users, a post is resolved only when both confirmed the return, and moderators only appear
in reports.
"""
import re
from datetime import datetime

import click
from PIL import Image, UnidentifiedImageError
from werkzeug.security import generate_password_hash

import db

PASSWORD = 'password123'           # every sample account uses this
SEED_IMAGES = db.ROOT / 'seed_images'
UPLOADS = db.ROOT / 'static' / 'uploads'
MAX_PHOTO_SIZE = 1600              # longest side in pixels after copying

# accounts
# sample users skip the @oldwestbury.edu check because they are inserted directly.
SAMPLE_USERS = [
    (1, 'alice_j', 'alice.johnson@email.com'),
    (2, 'bob_s', 'bob.smith@email.com'),
    (3, 'carol_d', 'carol.davis@email.com'),
    (4, 'david_w', 'david.wilson@email.com'),
    (5, 'eva_m', 'eva.martinez@email.com'),
    (6, 'frank_a', 'frank.anderson@email.com'),
    (7, 'grace_t', 'grace.taylor@email.com'),
    (8, 'henry_t', 'henry.thomas@email.com'),
    (9, 'iris_m', 'iris.moore@email.com'),
    (10, 'jack_j', 'jack.jackson@email.com'),
    (11, 'karen_w', 'karen.white@email.com'),
    (12, 'leo_h', 'leo.harris@email.com'),
    (13, 'mia_c', 'mia.clark@email.com'),
    (14, 'nick_l', 'nick.lewis@email.com'),
    (15, 'olivia_r', 'olivia.robinson@email.com'),
    (16, 'paul_w', 'paul.walker@email.com'),
    (17, 'quinn_h', 'quinn.hall@email.com'),
    (18, 'rita_y', 'rita.young@email.com'),
    (19, 'sam_k', 'sam.king@email.com'),
    (20, 'tina_w', 'tina.wright@email.com'),
    (21, 'uma_l', 'uma.lopez@email.com'),
    (22, 'victor_h', 'victor.hill@email.com'),
    (23, 'wendy_s', 'wendy.scott@email.com'),
    (24, 'xavier_g', 'xavier.green@email.com'),
    (25, 'yvonne_a', 'yvonne.adams@email.com'),
    (26, 'zach_b', 'zach.baker@email.com'),
    (27, 'abby_n', 'abby.nelson@email.com'),
    (28, 'ben_c', 'ben.carter@email.com'),
    (29, 'chloe_m', 'chloe.mitchell@email.com'),
    (30, 'dan_p', 'dan.perez@email.com'),
    (31, 'elena_r', 'elena.roberts@email.com'),
    (32, 'felix_t', 'felix.turner@email.com'),
    (33, 'gina_p', 'gina.phillips@email.com'),
    (34, 'ian_c', 'ian.campbell@email.com'),
    (35, 'judy_p', 'judy.parker@email.com'),
    (36, 'kyle_e', 'kyle.evans@email.com'),
    (37, 'laura_e', 'laura.edwards@email.com'),
    (38, 'matt_c', 'matt.collins@email.com'),
    (39, 'nora_s', 'nora.stewart@email.com'),
    (40, 'owen_s', 'owen.sanchez@email.com'),
    (41, 'paige_m', 'paige.morris@email.com'),
    (42, 'rex_r', 'rex.rogers@email.com'),
    (43, 'sue_r', 'sue.reed@email.com'),
    (44, 'tom_c', 'tom.cook@email.com'),
    (45, 'vera_m', 'vera.morgan@email.com'),
    (46, 'will_b', 'will.bell@email.com'),
    (47, 'xena_m', 'xena.murphy@email.com'),
    (48, 'yuri_b', 'yuri.bailey@email.com'),
    (49, 'zoe_r', 'zoe.rivera@email.com'),
    (50, 'alan_c', 'alan.cook@email.com'),
]
TEAM = [  # (id, username, email): all moderators
    (51, 'eric30', 'elee30@oldwestbury.edu'),
    (52, 'sgupta4', 'sgupta4@oldwestbury.edu'),
    (53, 'eahsan', 'eahsan@oldwestbury.edu'),
    (54, 'lsedra', 'lsedra@oldwestbury.edu'),
    (55, 'aabrar1', 'aabrar1@oldwestbury.edu'),
    (56, 'vpatel12', 'vpatel12@oldwestbury.edu'),
]

# ---------- Posts ----------
# (id, author, type, title, category, building, date, description, drop-off name or None, status)
# A photo is added when seed_images/ has a file named after the post, e.g. seed-01-black-umbrella.jpg
# (see seed_images/README.txt for every name)
POSTS = [
    (1, 5, 'Lost', 'Black Umbrella', 'Other', 'Library', '2026-10-01', 'Navy blue compact umbrella, wooden handle.', None, 'open'),
    (2, 12, 'Found', 'Silver Ring', 'Keys & IDs', 'Campus Center', '2026-10-05', 'Engraved band, found near the Campus Center cafeteria.', None, 'open'),
    (3, 20, 'Lost', 'Red Backpack', 'Bottles & bags', 'New Academic Building', '2026-10-10', 'North Face backpack with laptop inside.', None, 'open'),
    (4, 3, 'Found', 'Gold Watch', 'Keys & IDs', 'Recreation Center', '2026-10-12', 'Wristwatch, stainless steel, found in the gym.', None, 'open'),
    (5, 33, 'Lost', 'Keys', 'Keys & IDs', 'Campus Center', '2026-10-15', 'House and car keys on a blue keyring.', None, 'open'),
    (6, 8, 'Found', 'Wireless Earbuds', 'Electronics', 'Campus Center', '2026-10-18', 'White earbuds in charging case. Left at the Campus Center Information Desk.', 'Campus Center Information Desk', 'open'),
    (7, 41, 'Lost', 'Textbook: Calculus', 'Other', 'Library', '2026-10-20', 'Hardcover, name written inside cover.', None, 'open'),
    (8, 27, 'Found', 'Sunglasses', 'Other', 'New Academic Building', '2026-10-22', 'Ray-Ban aviators, black frame.', None, 'open'),
    (9, 14, 'Lost', 'Wallet', 'Keys & IDs', 'Library', '2026-10-25', 'Brown leather, ID and cards inside.', None, 'open'),
    (10, 48, 'Found', 'Cycling Helmet', 'Clothing', 'Recreation Center', '2026-10-28', 'White bike helmet, size M.', None, 'resolved'),
    (11, 19, 'Lost', 'Laptop Charger', 'Electronics', 'New Academic Building', '2026-10-30', 'USB-C 65W charger, braided cable.', None, 'open'),
    (12, 6, 'Found', 'Water Bottle', 'Bottles & bags', 'Recreation Center', '2026-11-02', 'Stainless steel bottle with stickers.', None, 'open'),
    (13, 44, 'Lost', 'Campus ID Card', 'Keys & IDs', 'Campus Center', '2026-11-04', 'Student ID, photo visible.', None, 'open'),
    (14, 30, 'Found', 'Running Shoes', 'Clothing', 'Recreation Center', '2026-11-06', 'Nike size 9, blue.', None, 'open'),
    (15, 2, 'Lost', 'Tablet', 'Electronics', 'Library', '2026-11-08', 'iPad in purple case.', None, 'open'),
    (16, 3, 'Lost', 'Blue Water Bottle', 'Bottles & bags', 'Recreation Center', '2026-10-03', 'Stainless steel water bottle with travel logo.', None, 'open'),
    (17, 12, 'Found', 'Leather Wallet', 'Keys & IDs', 'Campus Center', '2026-10-07', 'Brown leather wallet with ID and cards. Handed to University Police.', 'University Police', 'open'),
    (18, 25, 'Lost', 'iPhone 13', 'Electronics', 'Library', '2026-10-09', 'Blue iPhone 13 with cracked screen protector.', None, 'open'),
    (19, 8, 'Found', 'Nikon DSLR Camera', 'Electronics', 'New Academic Building', '2026-10-11', 'Black Nikon D3500 with 18-55mm lens kit.', None, 'resolved'),
    (20, 31, 'Lost', 'Winter Coat', 'Clothing', 'Campus Center', '2026-10-13', 'Black North Face puffer jacket, size M.', None, 'open'),
    (21, 19, 'Found', 'Wireless Mouse', 'Electronics', 'Library', '2026-10-14', 'Logitech MX Master 3, graphite gray.', None, 'open'),
    (22, 44, 'Lost', 'Graduation Cap', 'Clothing', 'Campus Center', '2026-10-16', 'Black mortar cap with 2026 tassel.', None, 'resolved'),
    (23, 7, 'Found', 'Compact Umbrella', 'Other', 'Campus Center', '2026-10-17', 'Black travel umbrella, auto-open.', None, 'open'),
    (24, 22, 'Lost', 'Scientific Calculator', 'Electronics', 'New Academic Building', '2026-10-19', 'TI-84 Plus CE, blue edition.', None, 'open'),
    (25, 38, 'Found', 'Hiking Backpack', 'Bottles & bags', 'Campus Center', '2026-10-21', 'Osprey Daylite backpack, teal color.', None, 'open'),
    (26, 15, 'Lost', 'Gold Necklace', 'Keys & IDs', 'Recreation Center', '2026-10-23', '14k gold chain with small pendant.', None, 'open'),
    (27, 29, 'Found', 'Running Shoes', 'Clothing', 'Recreation Center', '2026-10-24', 'Nike Air Pegasus, size 9, blue/white.', None, 'open'),
    (28, 41, 'Lost', 'iPad Air', 'Electronics', 'Library', '2026-10-26', 'Space gray iPad Air with purple case.', None, 'open'),
    (29, 11, 'Found', 'Over-ear Headphones', 'Electronics', 'Library', '2026-10-27', 'Sony WH-1000XM4, black.', None, 'open'),
    (30, 36, 'Lost', 'Bike Lock', 'Other', 'Recreation Center', '2026-10-29', 'Kryptonite U-lock, silver.', None, 'open'),
    (31, 20, 'Found', 'Laptop Sleeve', 'Bottles & bags', 'New Academic Building', '2026-10-31', '13-inch neoprene sleeve, charcoal.', None, 'open'),
    (32, 47, 'Lost', 'Employee ID Badge', 'Keys & IDs', 'Other', '2026-11-01', 'Photo ID badge with access chip.', None, 'open'),
    (33, 14, 'Found', 'Ceramic Coffee Mug', 'Other', 'Library', '2026-11-03', 'White mug with university logo. Left at the Library Circulation Desk.', 'Library Circulation Desk', 'open'),
    (34, 33, 'Lost', 'Travel Umbrella', 'Other', 'Library', '2026-11-05', 'Navy blue compact umbrella.', None, 'open'),
    (35, 27, 'Found', 'Aviator Sunglasses', 'Other', 'New Academic Building', '2026-11-07', 'Ray-Ban classic, gold frame.', None, 'open'),
]

# ---------- Conversations ----------
# (id, post, responder, started, events). Each event is (time, who, kind, value):
#   who 'A' = the post's author, 'R' = the responder
#   kind 'msg' (text) | 'meet' ((time, place)) | 'drop' (drop-off name) | 'confirm' (None)
# The opening message and the meetup / drop-off messages are written exactly as MessageService writes them.
def T(text):
    return datetime.strptime(text, '%Y-%m-%d %H:%M')


CONVERSATIONS = [
    (1, 10, 16, T('2026-10-28 18:05'), [
        (T('2026-10-28 18:20'), 'A', 'msg', 'Hi! What color are the straps?'),
        (T('2026-10-28 18:31'), 'R', 'msg', 'Black straps, and there is a small scratch on the left side.'),
        (T('2026-10-28 18:40'), 'A', 'meet', (T('2026-10-30 14:30'), 'Recreation Center front desk')),
        (T('2026-10-28 18:42'), 'R', 'msg', 'Perfect, see you then.'),
        (T('2026-10-30 14:50'), 'A', 'confirm', None),
        (T('2026-10-30 15:02'), 'R', 'confirm', None),
        (T('2026-10-30 15:03'), 'R', 'msg', 'Got it, thank you so much!')]),
    (2, 14, 35, T('2026-11-06 12:10'), [
        (T('2026-11-06 12:40'), 'A', 'msg', 'Which brand and size are they?'),
        (T('2026-11-06 12:55'), 'R', 'msg', 'Nike, size 9, blue with a white swoosh.'),
        (T('2026-11-06 13:05'), 'R', 'meet', (T('2026-11-07 11:00'), 'Campus Center main entrance'))]),
    (3, 19, 25, T('2026-10-11 16:00'), [
        (T('2026-10-11 16:30'), 'A', 'msg', 'Can you tell me what is on the memory card?'),
        (T('2026-10-11 16:45'), 'R', 'msg', 'Photos from the campus soccer game on Oct 10.'),
        (T('2026-10-11 17:00'), 'A', 'drop', 'Library Circulation Desk'),
        (T('2026-10-12 10:15'), 'A', 'confirm', None),
        (T('2026-10-13 15:20'), 'R', 'confirm', None),
        (T('2026-10-13 15:21'), 'R', 'msg', 'Picked it up from the Library desk. Thanks!')]),
    (4, 25, 40, T('2026-10-21 19:00'), [
        (T('2026-10-21 19:30'), 'A', 'msg', 'What is inside the front pocket?'),
        (T('2026-10-21 19:41'), 'R', 'msg', 'A blue notebook and a phone charger.'),
        (T('2026-10-21 19:45'), 'A', 'meet', (T('2026-10-25 10:00'), 'Campus Center Information Desk')),
        (T('2026-10-25 10:20'), 'A', 'confirm', None)]),
    (5, 2, 7, T('2026-10-26 15:50'), [
        (T('2026-10-26 16:20'), 'A', 'msg', 'Can you describe the engraving?'),
        (T('2026-10-26 16:34'), 'R', 'msg', 'It says "A & J 2019" on the inside.')]),
    (6, 2, 30, T('2026-10-27 09:15'), [
        (T('2026-10-27 09:40'), 'A', 'msg', 'Someone else asked about this ring too. What does the engraving say?'),
        (T('2026-10-27 10:02'), 'R', 'msg', 'I am not sure, it was a gift. It is silver with a thin band.')]),
    (7, 18, 10, T('2026-10-10 12:00'), [
        (T('2026-10-10 12:05'), 'R', 'msg', 'Found it on a table on the second floor of the Library.'),
        (T('2026-10-10 12:30'), 'A', 'msg', 'That has to be mine! Can you leave it somewhere safe?'),
        (T('2026-10-10 12:40'), 'R', 'drop', 'University Police')]),
    (8, 9, 21, T('2026-10-25 20:10'), [
        (T('2026-10-25 20:25'), 'A', 'msg', 'Thank you! Is my student ID still inside?'),
        (T('2026-10-25 20:31'), 'R', 'msg', 'Yes, the ID and two cards are inside.'),
        (T('2026-10-25 20:35'), 'R', 'meet', (T('2026-10-27 13:00'), 'Library entrance'))]),
    (9, 22, 3, T('2026-10-17 10:00'), [
        (T('2026-10-17 10:20'), 'A', 'msg', 'Amazing, I need it for graduation photos.'),
        (T('2026-10-17 10:24'), 'R', 'meet', (T('2026-10-18 16:00'), 'Campus Center lobby')),
        (T('2026-10-18 16:15'), 'R', 'confirm', None),
        (T('2026-10-18 16:18'), 'A', 'confirm', None)]),
    (10, 28, 18, T('2026-10-27 08:40'), [
        (T('2026-10-27 09:05'), 'A', 'msg', 'Does it have a purple case?'),
        (T('2026-10-27 09:12'), 'R', 'msg', 'Yes, purple case with a sticker on the back.')]),
    (11, 31, 40, T('2026-11-01 11:00'), [
        (T('2026-11-01 11:40'), 'A', 'msg', 'Is there anything written on the tag?'),
        (T('2026-11-01 11:52'), 'R', 'msg', 'No tag, but there is a coffee stain near the zipper.')]),
    (12, 35, 46, T('2026-11-08 09:30'), [
        (T('2026-11-08 10:00'), 'A', 'msg', 'Which class were you in when you lost them?'),
        (T('2026-11-08 10:07'), 'R', 'msg', 'CS 4501 in the New Academic Building, Thursday morning.'),
        (T('2026-11-08 10:15'), 'A', 'meet', (T('2026-11-09 11:30'), 'New Academic Building lobby'))]),
]

# ---------- Reports ----------
# (id, reporter, post, reason, evidence, status, created). Post 2 is reported, so a moderator can read its chats.
REPORTS = [
    (1, 30, 8, 'Looks like the same sunglasses as post 35.', 'Same frame and same building, posted two weeks apart.', 'open', T('2026-11-08 12:00')),
    (2, 9, 2, 'The poster is asking for money before returning the ring.', None, 'open', T('2026-10-28 09:00')),
    (3, 22, 21, 'This post looks fake.', None, 'dismissed', T('2026-10-20 14:00')),
]

TABLES_TO_CLEAR = ['password_resets', 'notifications', 'reports', 'messages', 'conversations', 'posts', 'users']


def _when(t):
    """The date format MessageService uses in 'Meetup planned' messages."""
    return f'{t:%a, %b} {t.day} at {t:%I:%M %p}'.replace(' 0', ' ')


def _slug(title):
    return re.sub(r'[^a-z0-9]+', '-', title.lower()).strip('-')


def photo_name(post_id, title):
    """The file name a post's sample photo should have in seed_images/ (without the extension)."""
    return f'seed-{post_id:02d}-{_slug(title)}'


def _copy_photo(post_id, title):
    """Copy seed_images/seed-<title>.(jpg|jpeg|png) into static/uploads, the way real uploads are
    stored: re-saved by Pillow (which drops hidden metadata such as GPS) and resized if very large.
    Returns the stored file name, or None if there is no photo for this post."""
    stem = photo_name(post_id, title)
    source = next((p for ext in ('.jpg', '.jpeg', '.png', '.JPG', '.JPEG', '.PNG')
                   if (p := SEED_IMAGES / (stem + ext)).exists()), None)
    if not source:
        return None
    try:
        with Image.open(source) as image:
            fmt = image.format
            if fmt not in ('JPEG', 'PNG'):
                click.echo(f'  skipped {source.name}: only JPEG or PNG')
                return None
            image.thumbnail((MAX_PHOTO_SIZE, MAX_PHOTO_SIZE))
            if fmt == 'JPEG' and image.mode not in ('RGB', 'L'):
                image = image.convert('RGB')
            filename = stem + ('.png' if fmt == 'PNG' else '.jpg')
            UPLOADS.mkdir(parents=True, exist_ok=True)
            image.save(UPLOADS / filename, format=fmt)   # new file without the original metadata
            return filename
    except (UnidentifiedImageError, OSError) as e:
        click.echo(f'  skipped {source.name}: {e}')
        return None


def _messages(conv_id, post, responder, started, events, dropoffs):
    """Turn a conversation's events into message rows and its final meetup / drop-off / confirm state."""
    author = post[1]
    rows = [(conv_id, responder, 'I found your item!' if post[2] == 'Lost' else 'I think this is mine!', started)]
    state = dict(meeting_time=None, meeting_place=None, drop_off_id=None, author_confirmed=False, responder_confirmed=False)
    for when, who, kind, value in events:
        sender = author if who == 'A' else responder
        if kind == 'msg':
            rows.append((conv_id, sender, value, when))
        elif kind == 'meet':
            state.update(meeting_time=value[0], meeting_place=value[1], drop_off_id=None)
            rows.append((conv_id, sender, f'Meetup planned: {value[1]}, {_when(value[0])}.', when))
        elif kind == 'drop':
            location = dropoffs[value]
            state.update(meeting_time=None, meeting_place=None, drop_off_id=location['id'])
            rows.append((conv_id, sender, f"Drop-off planned: {location['name']} ({location['hours']}).", when))
        elif kind == 'confirm':
            state['author_confirmed' if who == 'A' else 'responder_confirmed'] = True
    return rows, state


def seed(conn):
    """Insert all the sample data. The tables must be empty."""
    with conn.cursor() as cur:
        cur.execute('SELECT id, name, hours FROM drop_off_locations')
        dropoffs = {row['name']: row for row in cur.fetchall()}

        click.echo(f'Creating {len(SAMPLE_USERS) + len(TEAM)} accounts (password: {PASSWORD})...')
        for user_id, username, email in SAMPLE_USERS + TEAM:
            role = 'moderator' if (user_id, username, email) in TEAM else 'user'
            cur.execute('INSERT INTO users (id, username, email, password_hash, role, is_verified) '
                        'VALUES (%s, %s, %s, %s, %s, TRUE)',
                        (user_id, username, email, generate_password_hash(PASSWORD), role))

        photos = 0
        for (post_id, author, kind, title, category, building, date, description,
             dropoff, status) in POSTS:
            image = _copy_photo(post_id, title)
            photos += image is not None
            cur.execute('INSERT INTO posts (id, author_id, type, title, category, building, date, description, '
                        'image_filename, drop_off_id, status) VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s)',
                        (post_id, author, kind, title, category, building, date, description, image,
                         dropoffs[dropoff]['id'] if dropoff else None, status))

        posts = {p[0]: p for p in POSTS}
        message_count = 0
        for conv_id, post_id, responder, started, events in CONVERSATIONS:
            rows, state = _messages(conv_id, posts[post_id], responder, started, events, dropoffs)
            cur.execute('INSERT INTO conversations (id, post_id, responder_id, meeting_time, meeting_place, '
                        'drop_off_id, author_confirmed, responder_confirmed, created_at) '
                        'VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s)',
                        (conv_id, post_id, responder, state['meeting_time'], state['meeting_place'],
                         state['drop_off_id'], state['author_confirmed'], state['responder_confirmed'], started))
            for row in rows:
                cur.execute('INSERT INTO messages (conversation_id, sender_id, body, created_at) '
                            'VALUES (%s, %s, %s, %s)', row)
            message_count += len(rows)

        for row in REPORTS:
            cur.execute('INSERT INTO reports (id, reporter_id, post_id, reason, evidence, status, created_at) '
                        'VALUES (%s, %s, %s, %s, %s, %s, %s)', row)

    click.echo(f'Added {len(POSTS)} posts ({photos} with photos), {len(CONVERSATIONS)} conversations, '
               f'{message_count} messages and {len(REPORTS)} reports.')


def register(app):
    """Adds the `flask --app app seed` command. Called from create_app() in app.py."""

    @app.cli.command('seed')
    @click.option('--reset', is_flag=True, help='Delete every user, post, chat, report and notification first.')
    def seed_command(reset):
        """Fill the database with sample data for testing and demos."""
        conn = db.connect()
        try:
            with conn.cursor() as cur:
                cur.execute('SELECT COUNT(*) AS n FROM users')
                has_data = cur.fetchone()['n'] > 0
            if has_data and not reset:
                raise click.ClickException('The database already has accounts. To delete everything and '
                                           'load the sample data again, run:  flask --app app seed --reset')
            if reset:
                click.confirm('This deletes EVERY user, post, conversation, message, report and '
                              'notification in the database. Continue?', abort=True)
                with conn.cursor() as cur:
                    cur.execute('SET FOREIGN_KEY_CHECKS = 0')
                    for table in TABLES_TO_CLEAR:
                        cur.execute(f'TRUNCATE TABLE {table}')
                    cur.execute('SET FOREIGN_KEY_CHECKS = 1')
            conn.begin()            # all or nothing: a failed seed leaves the tables empty
            try:
                seed(conn)
                conn.commit()
            except Exception:
                conn.rollback()
                raise
        finally:
            conn.close()
        click.echo('Done. Sign in with any sample email and password123, e.g. nick.lewis@email.com')
