# Red-Button — Internal Service Control Dashboard

A secure, lightweight web dashboard for managing Java services on an Ubuntu VM. View service status, perform graceful shutdowns, and maintain full audit trails — **no SSH required**.

![Python](https://img.shields.io/badge/Python-3.10+-blue)
![FastAPI](https://img.shields.io/badge/FastAPI-0.115-green)
![License](https://img.shields.io/badge/License-Internal-gray)

---

## Features

- **Service Monitoring** — Real-time status of all configured services (active/inactive)
- **Graceful Shutdown** — SIGTERM → wait → SIGKILL flow with configurable timeout
- **Audit Logging** — Every stop action logged with user, service, PID, and result
- **Cookie-based Auth** — Bcrypt-hashed passwords, signed session cookies
- **Dark Theme UI** — Clean, minimalist, auto-refreshing dashboard
- **Zero Database** — All config and logs stored in flat files (YAML + JSON)

---

## Quick Start

### Prerequisites

- Ubuntu 24.04
- Python 3.10+
- Java services running on known ports

### 1. Clone & Install

```bash
cd /opt
git clone <repo-url> red-button
cd red-button

python3 -m venv venv
source venv/bin/activate
pip install -r requirements.txt
```

### 2. Configure

**Services** — Edit `config/services.yaml`:
```yaml
services:
  - name: user-service
    port: 9001
  - name: order-service
    port: 9002
```

**Users** — Generate password hashes and edit `config/users.yaml`:
```bash
python scripts/hash_password.py yourpassword
```
```yaml
users:
  - username: admin
    password_hash: "$2b$12$..."
```

**App settings** — Edit `config/app.yaml` (host, port, session timeout, secret key).

### 3. Setup Sudoers

Create `/etc/sudoers.d/red-button`:
```bash
dashboard_user ALL=(ALL) NOPASSWD:/bin/kill
```

### 4. Run

**Development:**
```bash
source venv/bin/activate
uvicorn app.main:app --host 0.0.0.0 --port 8080 --reload
```

**Production (systemd):**
```bash
sudo cp red-button.service /etc/systemd/system/
sudo systemctl daemon-reload
sudo systemctl enable red-button
sudo systemctl start red-button
```

### 5. Access

Open `http://<vm-ip>:8080` in your browser.

---

## Project Structure

```
red-button/
├── app/
│   ├── main.py          # FastAPI app & routes
│   ├── config.py         # YAML config loader
│   ├── auth.py           # Authentication & sessions
│   ├── services.py       # Service detection & stop logic
│   ├── audit.py          # Audit log writer/reader
│   └── logger.py         # Application logging
├── static/               # CSS & JS
├── templates/            # HTML templates
├── config/               # YAML configuration
├── scripts/              # Utilities
├── logs/                 # Runtime logs (auto-created)
├── requirements.txt
├── red-button.service          # Systemd unit
└── README.md
```

---

## Security Notes

- Dashboard should bind to **internal network only**
- App runs as a **non-root** user (`dashboard_user`)
- Only configured services can be stopped (no arbitrary PID input)
- Kill commands go through `sudo /bin/kill` — no other sudo access
- **Change the default `secret_key`** in `config/app.yaml` before deployment
- **Change the default passwords** in `config/users.yaml` before deployment
