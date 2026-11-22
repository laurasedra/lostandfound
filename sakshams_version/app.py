import os, uuid
from datetime import datetime, timezone
from functools import wraps
from pathlib import Path
from flask import Flask, jsonify, render_template, request, session, send_from_directory
from flask_sqlalchemy import SQLAlchemy
from werkzeug.security import generate_password_hash, check_password_hash
from werkzeug.utils import secure_filename
from sqlalchemy import or_, and_

ROOT = Path(__file__).resolve().parent
app = Flask(__name__, static_folder='static', template_folder='templates')
app.config.update(SECRET_KEY=os.environ.get('SECRET_KEY', 'dev-only-change-me'), SQLALCHEMY_DATABASE_URI=os.environ.get('DATABASE_URL', 'sqlite:///' + str(ROOT / 'findit.db')), SQLALCHEMY_TRACK_MODIFICATIONS=False, MAX_CONTENT_LENGTH=5*1024*1024, SESSION_COOKIE_HTTPONLY=True, SESSION_COOKIE_SAMESITE='Lax')
app.config['SESSION_COOKIE_SECURE'] = os.environ.get('COOKIE_SECURE') == '1'
db = SQLAlchemy(app)
UPLOADS = ROOT / 'static' / 'uploads'; UPLOADS.mkdir(parents=True, exist_ok=True)
CATEGORIES = {'Electronics', 'Keys', 'Wallets & Bags', 'Clothing', 'Documents', 'Other'}

class User(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(80), nullable=False)
    email = db.Column(db.String(255), unique=True, nullable=False, index=True)
    password_hash = db.Column(db.String(255), nullable=False)
    created_at = db.Column(db.DateTime, default=lambda: datetime.now(timezone.utc))

class Post(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey('user.id'), nullable=False)
    type = db.Column(db.String(10), nullable=False)
    title = db.Column(db.String(80), nullable=False)
    category = db.Column(db.String(50), nullable=False)
    location = db.Column(db.String(180), nullable=False)
    date = db.Column(db.String(10), nullable=False)
    description = db.Column(db.Text, nullable=False)
    image_filename = db.Column(db.String(100))
    status = db.Column(db.String(20), default='open', nullable=False)
    created_at = db.Column(db.DateTime, default=lambda: datetime.now(timezone.utc))
    user = db.relationship('User')

class Message(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    sender_id = db.Column(db.Integer, db.ForeignKey('user.id'), nullable=False)
    recipient_id = db.Column(db.Integer, db.ForeignKey('user.id'), nullable=False)
    body = db.Column(db.Text, nullable=False)
    created_at = db.Column(db.DateTime, default=lambda: datetime.now(timezone.utc))

def current_user():
    return db.session.get(User, session['user_id']) if session.get('user_id') else None

def login_required(fn):
    @wraps(fn)
    def wrapper(*args, **kwargs):
        if not current_user(): return jsonify(error='Please log in.'), 401
        return fn(*args, **kwargs)
    return wrapper

def serialize_post(p):
    return dict(id=p.id, user_id=p.user_id, user_name=p.user.name, type=p.type, title=p.title, category=p.category, location=p.location, date=p.date, description=p.description, status=p.status, image_url=('/static/uploads/'+p.image_filename if p.image_filename else None), created_at=p.created_at.isoformat())

@app.get('/')
def login_page(): return render_template('index.html')
@app.get('/register')
def register_page(): return render_template('register.html')
@app.get('/create-post')
def create_page(): return render_template('create-post.html')
@app.get('/messages')
def messages_page(): return render_template('messages.html')
@app.get('/explore')
def explore_page(): return render_template('explore.html')

@app.post('/api/register')
def register():
    data = request.get_json(silent=True) or {}
    name = str(data.get('name','')).strip(); email = str(data.get('email','')).strip().lower(); password = str(data.get('password',''))
    if not name or len(name)>80 or '@' not in email or len(email)>255 or len(password)<8: return jsonify(error='Enter a name, valid email and password of at least 8 characters.'), 400
    if db.session.scalar(db.select(User).filter_by(email=email)): return jsonify(error='Email already registered.'), 409
    user = User(name=name, email=email, password_hash=generate_password_hash(password)); db.session.add(user); db.session.commit()
    session.clear(); session['user_id']=user.id
    return jsonify(id=user.id, name=user.name, email=user.email), 201

@app.post('/api/login')
def login():
    data=request.get_json(silent=True) or {}; email=str(data.get('email','')).strip().lower()
    user=db.session.scalar(db.select(User).filter_by(email=email))
    if not user or not check_password_hash(user.password_hash, str(data.get('password',''))): return jsonify(error='Invalid email or password.'), 401
    session.clear(); session['user_id']=user.id
    return jsonify(id=user.id, name=user.name, email=user.email)

@app.post('/api/logout')
def logout(): session.clear(); return jsonify(ok=True)

@app.get('/api/me')
@login_required
def me():
    user=current_user(); return jsonify(id=user.id, name=user.name, email=user.email)

@app.get('/api/users')
@login_required
def users():
    q=str(request.args.get('q','')).strip()[:80]
    query=db.select(User).where(User.id != current_user().id)
    if q: query=query.where(or_(User.name.ilike('%'+q+'%'),User.email.ilike('%'+q+'%')))
    return jsonify([dict(id=u.id,name=u.name,email=u.email) for u in db.session.scalars(query.limit(40)).all()])

@app.get('/api/posts')
@login_required
def posts():
    query=db.select(Post).order_by(Post.created_at.desc(),Post.id.desc())
    kind=request.args.get('type',''); q=str(request.args.get('q','')).strip()[:100]
    if kind in ('Lost','Found'): query=query.where(Post.type==kind)
    if q: query=query.where(or_(Post.title.ilike('%'+q+'%'),Post.location.ilike('%'+q+'%'),Post.description.ilike('%'+q+'%')))
    return jsonify([serialize_post(p) for p in db.session.scalars(query.limit(100)).all()])

@app.post('/api/posts')
@login_required
def add_post():
    data=request.form; kind=data.get('type',''); title=data.get('title','').strip(); category=data.get('category',''); location=data.get('location','').strip(); date=data.get('date',''); description=data.get('description','').strip()
    try: datetime.strptime(date,'%Y-%m-%d')
    except ValueError: return jsonify(error='Invalid date.'), 400
    if kind not in ('Lost','Found') or category not in CATEGORIES or not title or len(title)>80 or not location or len(location)>180 or not description or len(description)>5000: return jsonify(error='Please complete all fields correctly.'),400
    file=request.files.get('photo'); filename=None
    if file and file.filename:
        from PIL import Image, UnidentifiedImageError
        try:
            file.stream.seek(0)
            image=Image.open(file.stream); image.verify(); file.stream.seek(0)
            image=Image.open(file.stream)
            if image.format not in ('PNG','JPEG'): return jsonify(error='Only PNG or JPEG images are allowed.'),400
            ext='.png' if image.format=='PNG' else '.jpg'; filename=uuid.uuid4().hex+ext
            image.save(UPLOADS/filename, format='PNG' if ext=='.png' else 'JPEG')
        except (UnidentifiedImageError, OSError, ValueError): return jsonify(error='Invalid image.'),400
    post=Post(user_id=current_user().id,type=kind,title=title,category=category,location=location,date=date,description=description,image_filename=filename)
    db.session.add(post);db.session.commit();return jsonify(serialize_post(post)),201

@app.patch('/api/posts/<int:post_id>')
@login_required
def update_post(post_id):
    p=db.session.get(Post,post_id)
    if not p: return jsonify(error='Post not found.'),404
    if p.user_id!=current_user().id: return jsonify(error='Not authorized.'),403
    status=(request.get_json(silent=True) or {}).get('status')
    if status not in ('open','resolved'): return jsonify(error='Invalid status.'),400
    p.status=status;db.session.commit();return jsonify(serialize_post(p))

@app.delete('/api/posts/<int:post_id>')
@login_required
def delete_post(post_id):
    p=db.session.get(Post,post_id)
    if not p: return jsonify(error='Post not found.'),404
    if p.user_id!=current_user().id: return jsonify(error='Not authorized.'),403
    image=p.image_filename;db.session.delete(p);db.session.commit()
    if image: (UPLOADS/image).unlink(missing_ok=True)
    return jsonify(ok=True)

@app.get('/api/conversations')
@login_required
def conversations():
    uid=current_user().id
    msgs=db.session.scalars(db.select(Message).where(or_(Message.sender_id==uid,Message.recipient_id==uid)).order_by(Message.created_at.desc(),Message.id.desc())).all()
    seen=set(); result=[]
    for m in msgs:
        other=m.recipient_id if m.sender_id==uid else m.sender_id
        if other in seen: continue
        seen.add(other); user=db.session.get(User,other)
        result.append(dict(user_id=other,name=user.name,last_message=m.body,created_at=m.created_at.isoformat()))
    return jsonify(result)

@app.get('/api/messages/<int:other_id>')
@login_required
def get_messages(other_id):
    uid=current_user().id
    if not db.session.get(User,other_id) or other_id==uid: return jsonify(error='User not found.'),404
    query=db.select(Message).where(or_(and_(Message.sender_id==uid,Message.recipient_id==other_id),and_(Message.sender_id==other_id,Message.recipient_id==uid))).order_by(Message.created_at,Message.id)
    return jsonify([dict(id=m.id,sender_id=m.sender_id,recipient_id=m.recipient_id,body=m.body,created_at=m.created_at.isoformat()) for m in db.session.scalars(query.limit(500)).all()])

@app.post('/api/messages')
@login_required
def send_message():
    data=request.get_json(silent=True) or {}; uid=current_user().id
    try: recipient=int(data.get('recipient_id'))
    except (TypeError,ValueError): return jsonify(error='Invalid recipient.'),400
    body=str(data.get('body','')).strip()
    if recipient==uid or not db.session.get(User,recipient): return jsonify(error='Recipient not found.'),404
    if not body or len(body)>2000: return jsonify(error='Message must be 1–2000 characters.'),400
    m=Message(sender_id=uid,recipient_id=recipient,body=body);db.session.add(m);db.session.commit()
    return jsonify(id=m.id,sender_id=uid,recipient_id=recipient,body=body,created_at=m.created_at.isoformat()),201

@app.errorhandler(413)
def too_large(e): return jsonify(error='Upload exceeds 5 MB.'),413

with app.app_context(): db.create_all()

if __name__=='__main__': app.run(debug=os.environ.get('FLASK_DEBUG')=='1')
