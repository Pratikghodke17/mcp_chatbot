# Production Deployment Guide

## Why the Development Server Warning?

Flask's built-in development server shows a warning because it's **not suitable for production**. It's single-threaded, has security issues, and lacks production features.

## Production Setup

### Option 1: Using Gunicorn (Recommended for Linux/Unix)

1. **Install Gunicorn:**
   ```bash
   pip install gunicorn
   ```

2. **Start in Production Mode:**
   ```bash
   ./start.sh api production
   ```
   
   Or use the production script:
   ```bash
   ./start_production.sh
   ```

3. **Manual Gunicorn Command:**
   ```bash
   export FLASK_ENV=production
   export FLASK_DEBUG=False
   gunicorn -w 4 -b 0.0.0.0:5000 --access-logfile - --error-logfile - chatbot_api:app
   ```

### Option 2: Using Waitress (Cross-platform)

1. **Install Waitress:**
   ```bash
   pip install waitress
   ```

2. **Start in Production Mode:**
   ```bash
   ./start.sh api production
   ```

3. **Manual Waitress Command:**
   ```bash
   export FLASK_ENV=production
   export FLASK_DEBUG=False
   waitress-serve --host=0.0.0.0 --port=5000 chatbot_api:app
   ```

## Environment Variables

Set these environment variables for production:

```bash
# Flask Configuration
export FLASK_ENV=production
export FLASK_DEBUG=False

# API Configuration
export CHATBOT_API_HOST=0.0.0.0
export CHATBOT_API_PORT=5000

# CORS Configuration (restrict to your frontend URLs)
export CORS_ORIGINS=http://10.142.124.206:4200,http://localhost:4200

# MCP Server
export MCP_SERVER_URL=http://10.142.124.206:8000

# Gunicorn Workers (if using Gunicorn)
export GUNICORN_WORKERS=4
```

## Production Checklist

- [ ] Install a production WSGI server (gunicorn or waitress)
- [ ] Set `FLASK_ENV=production`
- [ ] Set `FLASK_DEBUG=False`
- [ ] Configure CORS to restrict origins (not `*`)
- [ ] Use a reverse proxy (nginx/apache) for SSL/HTTPS
- [ ] Set up proper logging
- [ ] Configure firewall rules
- [ ] Set up process management (systemd/supervisor)
- [ ] Enable rate limiting
- [ ] Set up monitoring and alerts

## Running as a Service (systemd)

Create `/etc/systemd/system/chatbot-api.service`:

```ini
[Unit]
Description=Chatbot API Service
After=network.target

[Service]
Type=simple
User=your-user
WorkingDirectory=/home/si_jrcsapp/pratik/mcp-chatbot
Environment="FLASK_ENV=production"
Environment="FLASK_DEBUG=False"
Environment="CHATBOT_API_PORT=5000"
Environment="CHATBOT_API_HOST=0.0.0.0"
ExecStart=/usr/bin/gunicorn -w 4 -b 0.0.0.0:5000 chatbot_api:app
Restart=always

[Install]
WantedBy=multi-user.target
```

Then:
```bash
sudo systemctl daemon-reload
sudo systemctl enable chatbot-api
sudo systemctl start chatbot-api
sudo systemctl status chatbot-api
```

## Security Recommendations

1. **CORS**: Restrict to specific origins, not `*`
2. **HTTPS**: Use a reverse proxy (nginx) with SSL certificates
3. **Firewall**: Only expose necessary ports
4. **Rate Limiting**: Implement rate limiting to prevent abuse
5. **Input Validation**: Validate all inputs
6. **Error Handling**: Don't expose stack traces in production
7. **Logging**: Log errors but don't expose sensitive data

## Quick Start

```bash
# Install production server
pip install gunicorn

# Start in production mode
./start.sh api production
```

The warning will disappear and the API will run in production mode!

