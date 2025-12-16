# NeonBoard 炫彩留言板

这是一个基于 Flask 构建的现代化、响应式留言板系统。采用了极具未来感的玻璃拟态（Glassmorphism）设计风格，支持图片上传、点赞、评论等社区互动功能。

## ✨ 主要功能

- **🎨 炫酷设计**：全动态背景，精致的玻璃拟态 UI，适配 PC 和移动端。
- **👥 用户系统**：注册、登录、个人中心、注销。
- **📝 社区互动**：发布多彩留言、上传图片、发表评论。
- **❤️ 点赞功能**：支持对喜欢的留言进行点赞。
- **☁️ 云端部署**：针对 Vercel 进行了优化，支持 PostgreSQL 数据库连接。

## 🛠️ 技术栈

- **后端**: Python, Flask, Flask-SQLAlchemy, Flask-Login
- **前端**: HTML5, CSS3 (原生), JavaScript
- **数据库**: SQLite (本地开发), TiDB / MySQL (生产环境)

## 🚀 快速开始

### 1. 本地环境搭建

确保你的电脑安装了 Python 3.8+。

```bash
# 1. 克隆或下载本项目到本地
# 2. 进入项目目录
cd NeonBoard

# 3. 创建虚拟环境 (推荐)
python -m venv venv
# Windows 激活:
.\venv\Scripts\activate
# Mac/Linux 激活:
source venv/bin/activate

# 4. 安装依赖
pip install -r requirements.txt

# 5. 运行项目
python app.py
```

浏览器访问: `http://127.0.0.1:5000`

### 2. 部署到 Vercel (使用 TiDB)

本项目已配置 `vercel.json`，可直接部署。

1. **准备数据库**: 推荐使用 [TiDB Cloud](https://tidbcloud.com/) (Serverless MySQL 兼容数据库)。
   - 注册并创建一个免费集群。
   - 获取连接字符串，它通常看起来像: `mysql+pymysql://<user>:<password>@<host>:4000/<dbname>?ssl_ca=/etc/ssl/cert.pem&ssl_verify_cert=true`
   - **注意**: 确保连接字符串中包含 SSL 参数，因为 TiDB Cloud 强制 SSL。

2. **设置环境变量**:
   在 Vercel 项目设置中，添加环境变量：
   - `DATABASE_URL`: 你的 TiDB 连接字符串。如果你的提供商给的是 `mysql://...`，请在本项目的环境变量中设置为 `mysql://...`，程序会自动处理为 `mysql+pymysql://`。
   - `SECRET_KEY`: 随机生成的复杂字符串。

3. **注意事项**:
   - Vercel 文件系统是只读的，**图片上传功能在 Vercel 上默认无法持久保存**。

## 📂 项目结构

```
NeonBoard/
├── app.py              # 主程序入口，路由逻辑
├── models.py           # 数据库模型 (User, Message, Like, Comment)
├── requirements.txt    # 项目依赖
├── vercel.json         # Vercel 部署配置
├── static/             # 静态资源 (CSS, 图片上传目录)
└── templates/          # HTML 模板文件
```

## 📝 许可证

MIT License. 欢迎学习和修改。
