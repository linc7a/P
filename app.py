import os
import random
from flask import Flask, render_template, redirect, url_for, flash, request, abort
from flask_login import LoginManager, login_user, login_required, logout_user, current_user
from werkzeug.security import generate_password_hash, check_password_hash
from werkzeug.security import generate_password_hash, check_password_hash
from werkzeug.utils import secure_filename
from dotenv import load_dotenv
from models import db, User, Message, Comment, Like
from datetime import datetime, timedelta

load_dotenv()

app = Flask(__name__)
app.config['SECRET_KEY'] = 'your_secret_key_here_repleace_me'

# Database Configuration for TiDB / MySQL
database_url = os.environ.get('DATABASE_URL')

# If DATABASE_URL is not provided, try to construct it from individual components
if not database_url:
    db_host = os.environ.get('DB_HOST')
    db_user = os.environ.get('DB_USERNAME')
    db_password = os.environ.get('DB_PASSWORD')
    db_name = os.environ.get('DB_DATABASE')
    db_port = os.environ.get('DB_PORT', '4000')
    
    if db_host and db_user and db_password and db_name:
        db_user = db_user.strip("'").strip('"')
        db_password = db_password.strip("'").strip('"')
        db_name = db_name.strip("'").strip('"')
        
        # TiDB Cloud requires secure connection. Use certifi for CA.
        import certifi
        ca_path = certifi.where()
        database_url = f"mysql+pymysql://{db_user}:{db_password}@{db_host}:{db_port}/{db_name}?ssl_ca={ca_path}&ssl_verify_cert=true"

if not database_url:
    raise ValueError("No database configuration found! Please set DATABASE_URL or DB_HOST/DB_USER/DB_PASSWORD/DB_NAME environment variables for TiDB.")

if database_url.startswith("mysql://"):
    database_url = database_url.replace("mysql://", "mysql+pymysql://", 1)
elif database_url.startswith("tidb://"):
    database_url = database_url.replace("tidb://", "mysql+pymysql://", 1)

# FORCE TIDB/MySQL - No SQLite fallback
app.config['SQLALCHEMY_DATABASE_URI'] = database_url
# 优化连接池配置：
# pool_recycle: 280秒回收连接，防止被云数据库防火墙切断（通常是5分钟）
# pool_pre_ping: 每次从池中获取连接前先 ping 一下，如果断了就自动重连（解决 OperationalError 2013 关键）
# pool_size: 保持的连接数
# max_overflow: 当连接数不够时，允许额外创建的连接数
app.config['SQLALCHEMY_ENGINE_OPTIONS'] = {
    'pool_recycle': 280,
    'pool_pre_ping': True,
    'pool_size': 10,
    'max_overflow': 20,
    'pool_timeout': 30
}
app.config['UPLOAD_FOLDER'] = os.path.join('static', 'uploads') # Better path handling
app.config['ALLOWED_EXTENSIONS'] = {'png', 'jpg', 'jpeg', 'gif'}

# Vercel Read-Only File System handling for uploads (Note: In production Vercel, local uploads vanish. 
# For a real persistent app, an external S3/Blob storage is needed. 
# This implementation warns the user but allows local operation.)
if not os.path.exists(app.config['UPLOAD_FOLDER']):
    try:
        os.makedirs(app.config['UPLOAD_FOLDER'])
    except OSError:
        pass # Likely read-only filesystem

db.init_app(app)
login_manager = LoginManager()
login_manager.login_view = 'login'
login_manager.login_message = "请先登录以访问此页面。"
login_manager.init_app(app)

@login_manager.user_loader
def load_user(user_id):
    return User.query.get(int(user_id))

def allowed_file(filename):
    return '.' in filename and \
           filename.rsplit('.', 1)[1].lower() in app.config['ALLOWED_EXTENSIONS']

def get_random_color():
    colors = ['#FF6B6B', '#4ECDC4', '#45B7D1', '#FFA07A', '#98D8C8', '#F7DC6F', '#BB8FCE']
    return random.choice(colors)

# Custom Filter for Timezone (UTC -> UTC+8 for China)
@app.template_filter('datetimeformat')
def datetimeformat(value, format='%Y-%m-%d %H:%M'):
    if value is None:
        return ""
    # Assuming value is UTC, add 8 hours for Beijing Time
    local_time = value + timedelta(hours=8)
    return local_time.strftime(format)

# Debug: Print Database Connection Info
print(f" * DEBUG: Active Database URL: {app.config['SQLALCHEMY_DATABASE_URI'].split('@')[-1] if '@' in app.config['SQLALCHEMY_DATABASE_URI'] else app.config['SQLALCHEMY_DATABASE_URI']}")
if 'sqlite' in app.config['SQLALCHEMY_DATABASE_URI']:
    print(" * WARNING: Using Local SQLite. Check your .env file if you intended to use TiDB.")
else:
    print(" * SUCCESS: Configured to use remote database (TiDB/MySQL).")

@app.route('/')
def welcome():
    if current_user.is_authenticated:
        return redirect(url_for('community'))
    return render_template('welcome.html')

@app.route('/register', methods=['GET', 'POST'])
def register():
    if request.method == 'POST':
        username = request.form.get('username')
        password = request.form.get('password')
        
        if User.query.filter_by(username=username).first():
            flash('用户名已存在。', 'danger')
            return redirect(url_for('register'))
            
        hashed_password = generate_password_hash(password, method='scrypt')
        new_user = User(username=username, password_hash=hashed_password)
        db.session.add(new_user)
        db.session.commit()
        
        login_user(new_user)
        flash('注册成功！欢迎加入社区。', 'success')
        return redirect(url_for('community'))
    return render_template('auth.html', is_register=True)

@app.route('/login', methods=['GET', 'POST'])
def login():
    if request.method == 'POST':
        username = request.form.get('username')
        password = request.form.get('password')
        user = User.query.filter_by(username=username).first()
        
        if user and check_password_hash(user.password_hash, password):
            login_user(user)
            flash('欢迎回来！', 'success')
            return redirect(url_for('community'))
        else:
            flash('登录失败，请检查用户名或密码。', 'danger')
    return render_template('auth.html', is_register=False)

@app.route('/logout')
@login_required
def logout():
    logout_user()
    flash('您已退出登录。', 'info')
    return redirect(url_for('welcome'))

@app.route('/community')
@login_required
def community():
    messages = Message.query.order_by(Message.timestamp.desc()).all()
    return render_template('community.html', messages=messages)

@app.route('/post', methods=['POST'])
@login_required
def post_message():
    content = request.form.get('content')
    image = request.files.get('image')
    
    if not content and not image:
         flash('内容不能为空哦。', 'warning')
         return redirect(url_for('community'))

    filename = None
    if image and allowed_file(image.filename):
        filename = secure_filename(image.filename)
        import time
        filename = str(int(time.time())) + "_" + filename
        # WARNING: This works locally but not persistently on Vercel without external storage
        save_path = os.path.join(app.config['UPLOAD_FOLDER'], filename)
        try:
            image.save(save_path)
        except OSError:
            flash('上传图片失败（可能是只读环境）。', 'warning')
            filename = None # Fallback
    
    ip = request.remote_addr
    color = get_random_color()
    
    new_message = Message(content=content, image_filename=filename, user_id=current_user.id, ip_address=ip, color_theme=color)
    db.session.add(new_message)
    db.session.commit()
    flash('发布成功！', 'success')
    return redirect(url_for('community'))

@app.route('/comment/<int:message_id>', methods=['POST'])
@login_required
def comment(message_id):
    content = request.form.get('content')
    message = Message.query.get_or_404(message_id)
    if content:
        new_comment = Comment(content=content, user_id=current_user.id, message_id=message.id)
        db.session.add(new_comment)
        db.session.commit()
        flash('评论已添加。', 'success')
    return redirect(url_for('community'))

@app.route('/like/<int:message_id>', methods=['POST'])
@login_required
def like_message(message_id):
    message = Message.query.get_or_404(message_id)
    existing_like = Like.query.filter_by(user_id=current_user.id, message_id=message.id).first()
    
    if existing_like:
        db.session.delete(existing_like)
        flash('取消点赞。', 'info')
    else:
        new_like = Like(user_id=current_user.id, message_id=message.id)
        db.session.add(new_like)
        flash('点赞成功！', 'success')
    
    db.session.commit()
    return redirect(url_for('community')) # In a real SPA, this would be AJAX

@app.route('/profile')
@login_required
def profile():
    user_messages = Message.query.filter_by(user_id=current_user.id).order_by(Message.timestamp.desc()).all()
    return render_template('profile.html', messages=user_messages)

@app.route('/delete/<int:message_id>', methods=['POST'])
@login_required
def delete_message(message_id):
    message = Message.query.get_or_404(message_id)
    if message.author != current_user:
        abort(403)
    db.session.delete(message)
    db.session.commit()
    flash('留言已删除。', 'success')
    return redirect(url_for('profile'))

@app.route('/about')
def about():
    return render_template('about.html')

if __name__ == '__main__':
    with app.app_context():
        db.create_all()
    app.run(debug=True, host='0.0.0.0', port=5000)
