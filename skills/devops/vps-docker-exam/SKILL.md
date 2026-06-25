---
name: vps-docker-exam
title: Docker on VPS — Setup, Compose, Production Hosting, and Interview Prep
description: "Install Docker on any VPS, deploy WordPress+MySQL with Compose, host Laravel/self-contained apps on a VPS, and prep for exam theory (volumes, networking, port mapping, healthchecks, web servers vs self-contained binaries)."
version: 1.2.0
category: devops
tags: [docker, docker-compose, wordpress, mysql, vps, exam-prep, laravel, hosting, apache, production-deployment]
---

# Docker on VPS — Setup, Compose, and Interview Prep

Install, deploy, and understand Docker for hands-on exams and interviews.

---

## Installation

### One-liner (any Debian/Ubuntu VPS)
```bash
curl -fsSL https://get.docker.com | sh
```

This works on:
- Full KVM/Proxmox VMs
- Virtuozzo/OpenVZ containers (kernel 3.10+) — despite common belief that Docker won't work in containers, it does when overlayfs + user namespaces are available
- Bare metal

Verify:
```bash
docker --version        # e.g. Docker version 29.6.0
docker compose version  # e.g. Docker Compose version v5.1.4
docker run hello-world  # pulls image and prints success
```

---

## WordPress + MySQL with Docker Compose

Classic exam/test deployment pattern:

```yaml
# docker-compose.yml
services:
  db:
    image: mysql:8.0
    container_name: wordpress_db
    restart: always
    environment:
      MYSQL_ROOT_PASSWORD: pass123
      MYSQL_DATABASE: wordpress
      MYSQL_USER: wpuser
      MYSQL_PASSWORD: wppass
    volumes:
      - db_data:/var/lib/mysql
    healthcheck:
      test: ["CMD", "mysqladmin", "ping", "-h", "localhost"]
      interval: 5s
      timeout: 3s
      retries: 10
      start_period: 30s

  wordpress:
    image: wordpress:latest
    container_name: wordpress_app
    restart: always
    ports:
      - "8080:80"
    environment:
      WORDPRESS_DB_HOST: db:3306
      WORDPRESS_DB_USER: wpuser
      WORDPRESS_DB_PASSWORD: wppass
      WORDPRESS_DB_NAME: wordpress
    volumes:
      - wp_data:/var/www/html
    depends_on:
      db:
        condition: service_healthy

volumes:
  db_data:
  wp_data:
```

Run:
```bash
docker compose up -d
docker compose ps         # check both are "Up"
docker compose logs wordpress | tail  # look for "AH00094: Command line" = success
curl http://VPS_IP:8080   # WordPress install page
```

> ⚠️ **Exam trap:** `depends_on: - db` alone only waits for the container to *start*, not for MySQL to be *ready*. MySQL can take 5-30s to initialize (especially first run creating data dir). Without healthcheck, WordPress starts, gets "Connection refused", and some examiners mark it as failed. **Always use `condition: service_healthy` + `mysqladmin ping`** — it waits until MySQL actually responds.

---

## Key Interview Theory

### Dockerfile: CMD vs RUN vs ENTRYPOINT

| Instruction | When it runs | Purpose |
|------------|-------------|---------|
| `RUN` | **Build time** (`docker build`) | Install packages, modify files, set up the image |
| `CMD` | **Run time** (`docker run`) | Default command — can be overridden by the user |
| `ENTRYPOINT` | **Run time** | Main command — harder to override (needs `--entrypoint` flag) |

**Typical exam question:** "You change CMD but the container still runs old command. Why?" → You need to rebuild the image (`docker build` changes CMD at build time).

### Dockerfile: COPY vs ADD

- `COPY` — copies files from host to image. Simple, preferred.
- `ADD` — like COPY, plus auto-extracts tar.gz and supports remote URLs. Can surprise you.
- **Exam tip:** always say COPY unless you need tar extraction.

### Volumes
- **Why?** Without volumes, data dies when the container dies.
- **Volume vs bind mount:** Volume = Docker-managed (`/var/lib/docker/volumes/`). Bind mount = you pick a path (`./data:/var/lib/mysql`).
- **MySQL MUST have a volume** or all data lost on restart.

### Networking
- **`db:3306`** — Compose creates an internal network. `db` is the service name, Docker DNS resolves it to the container's IP.
- **Why not `localhost`?** Each container has its own `localhost`. Cross-container = use service name.
- **MySQL port 3306 is NOT exposed to outside** — only WordPress inside the network can reach it.
- Default network type is `bridge` (per-project isolated network).

### Port Mapping (`host:container`)
- `"8080:80"` = **host:container** format
- **Left port (8080)** = what you type in the browser: `http://VPS_IP:8080`
- **Right port (80)** = what the app inside the container listens on — **fixed by the image, not your choice**
- **Why `"8080:8081"` fails for Apache?** Apache inside the WordPress image listens on port **80** by default. If you map `8080:8081`, the container sends traffic to port 8081 internally — but Apache isn't listening there. You'd need to reconfigure Apache inside the container first (rarely done in exams).
- **Why not use `"80:80"`?** Port 80 on the host may already be used by another service (Apache, Nginx, another container). Ports <1024 also need root. Use `"8080:80"` to avoid conflicts.
- **First port = external (what you connect to). Second = internal (what the app listens on). The left port is your choice; the right port is fixed by the image.**

### Environment Variables
- WordPress image reads `WORDPRESS_DB_HOST` etc. to auto-generate `wp-config.php`
- MySQL image reads `MYSQL_ROOT_PASSWORD`, `MYSQL_DATABASE`, etc. to initialize the DB
- **Production:** use `.env` file or Docker secrets instead of hardcoding

### depends_on
- Ensures MySQL container starts before WordPress
- **Does NOT wait for MySQL to be ready** — only for the container to start. WordPress may get "connection refused" for a few seconds until MySQL finishes booting.
- **Exam trap:** Even with `depends_on` + healthcheck, WordPress has its own retry loop (~60s). If `compose ps` shows "Up" after 30s, it worked — the "connection refused" in logs is normal.

### docker-compose vs docker run
- Compose = declarative (YAML). `docker run` = imperative (CLI flags).
- Compose manages multi-container apps with one command.

### What's Inside the WordPress Docker Image

The official WordPress image (`wordpress:latest`) already has **Apache + PHP pre-installed and wired together**:
```
WordPress container:
  ├── Apache (port 80, already configured)
  ├── PHP (all extensions needed)
  ├── WordPress code (in /var/www/html)
  │   └── wp-content/ (uploads, themes, plugins)
```
- You **never need to configure Apache** when using Docker — it's ready to go.
- The only Apache-related exam question is: **"What port does Apache listen on inside the container?"** → Port 80.

### Apache vs Nginx

| | Apache | Nginx |
|---|--------|-------|
| Model | One process per connection (thread/process) | Event-driven, async (single thread handles many conns) |
| RAM | Higher per connection | Lower per connection |
| PHP | Built-in via `mod_php` (simple) | Needs PHP-FPM alongside (separate process) |
| Config | `.htaccess` per-directory (flexible) | No runtime per-directory overrides (faster) |
| Use case | Shared hosting, PHP apps, simplicity | High concurrency, reverse proxy, static files |

**Exam question:** "Would you use Apache or Nginx for a high-traffic WordPress site?" → Nginx + PHP-FPM for concurrency, Apache if simplicity matters.

---

## Exam Scoring Strategy (60% Praktik + 40% Teori)

Many Docker certification exams split marks this way. Know what they check.

### 60% Praktik — Containers Must Run

**Checklist before calling the supervisor:**
```bash
docker compose up -d
sleep 30                              # wait for DB + WordPress to fully boot
docker compose ps                     # both must show "Up"
docker compose logs wordpress | tail  # look for "AH00094" (Apache ready)
curl -s http://VPS_IP:PORT | head     # must return HTML, not "connection refused"
```

**Common failure points (memorize these):**
1. **DB race condition** — `depends_on` without healthcheck → WordPress can't connect → examiner marks fail. *Fix: always use `condition: service_healthy` + `mysqladmin ping`*
2. **Port blocked** — container runs but firewall (UFW) blocks the port → "connection refused" from browser. *Fix: `ufw allow PORT/tcp`*
3. **Port already used** — `Error: port already allocated`. *Fix: change host port or `docker compose down` first*
4. **Volume data lost** — ran `docker compose down -v` accidentally → all data gone. *Fix: never use `-v` unless intentional*

**⚠️ Exam trick:** The WordPress image has a built-in retry loop (~60s). Even if you see "MySQL connection refused" in logs, it'll fix itself. Wait 30s and run `compose ps` again. If both are "Up", you're fine.

### 40% Teori — Common Questions

| Question | Answer |
|----------|--------|
| **Apa beda CMD dan RUN?** | RUN = pas build (instal package). CMD = pas run (perintah default) |
| **Apa beda COPY dan ADD?** | COPY = copy file. ADD = copy + bisa extrak tar.gz otomatis |
| **Apa beda image dan container?** | Image = template (read-only). Container = instance jalan (writable layer) |
| **Kenapa MySQL perlu volume?** | Biar data gak ilang pas container restart/dihapus |
| **Apa beda volume dan bind mount?** | Volume dikelola Docker, bind mount pilih folder sendiri |
| **Kenapa pake `8080:80` bukan `80:80`?** | Biar gak bentrok, gak perlu root |
| **Apa itu healthcheck?** | Perintah buat ngecek apakah service beneran siap (bukan cek container start) |
| **Gimana cara ganti upload max file WordPress?** | Mount file `php.ini` ke `/usr/local/etc/php/conf.d/custom.ini` |

### 3-Day Study Plan

| Day | Focus | Activities |
|:---:|-------|------------|
| **1** | Praktik dasar | Bikin `compose.yml` WordPress+MySQL, `docker compose up`, verifikasi. Ulang 3-5x sampai hafal |
| **2** | Teori + troubleshooting | Healthcheck, volume, `.env`, CMD/RUN/ENTRYPOINT, port mapping. Latih jelasin tiap baris compose |
| **3** | Simulasi | Hapus semua, bikin dari 0, tambah customisasi (php.ini). Pastiin bisa jawab "kenapa error ini?" dan "jelasin baris ini" |

---

## Quick Commands for Exam

| Action | Command |
|--------|---------|
| Start all | `docker compose up -d` |
| Check containers | `docker ps` |
| See logs | `docker compose logs -f` |
| Stop everything | `docker compose down` |
| Stop + delete volumes | `docker compose down -v` |
| SSH into container | `docker exec -it wordpress_app bash` |
| List images | `docker images` |
| Remove everything unused | `docker system prune -a` |

---

## Common Traps & Fixes

| Trap | Why It Happens | Fix |
|------|---------------|-----|
| **DB not ready** | `depends_on` only waits for container start, not MySQL readiness | Add healthcheck with `mysqladmin ping` + `condition: service_healthy` |
| **Port unreachable** | Docker container runs but firewall (UFW/IPTables) blocks the host port | `ufw allow 9123/tcp` or check `ufw status` |
| **Port conflict** | Two services on same host port ("port already allocated") | Change left port: `"8080:80"` instead of `"80:80"` |
| **Apache 403** | Apache blocks `/tmp` directories (world-writable security rule) | Move project to `/var/www/` or `/opt/` |
| **SQLite/Laravel 500** | `www-data` user can't write to database file owned by `root` | `chown -R www-data:www-data storage database` |
| **Volume data loss** | `docker compose down` without `-v` preserves volumes, but `docker compose down -v` deletes them | Use named volumes; never `-v` in production |

---

## Production Hosting Patterns (Beyond Docker)

Not every app needs Docker. Understand when to use what.

### Self-contained apps (no web server needed)
Some programming languages have built-in HTTP servers — the binary IS the web server:

| App | Language | How it serves |
|-----|----------|--------------|
| Vikunja | Go | Opens port directly, speaks HTTP |
| jcode | Rust | Built-in HTTP listener |
| Python Flask | Python | `app.run()` or `python -m http.server` |
| Node.js Express | JavaScript | `app.listen(3000)` |

**Hosting:** Just run the binary. No Apache/Nginx required unless you need a reverse proxy for domain routing.

### PHP apps (need Apache or Nginx)
PHP is not a web server — it's a language processor. It needs a web server in front:

```
Browser → Apache (:80) → "this is a .php file" → PHP interpreter → HTML back to browser
```

**WordPress, Laravel, and any PHP app** need Apache (or Nginx + PHP-FPM). The official WordPress Docker image bundles Apache inside the container.

### Laravel: Dev vs Production

**`php artisan serve --port=9132 --host=0.0.0.0`** — PHP's built-in dev server.
- ✅ Quick testing, local dev
- ❌ **Single-threaded** — one request at a time. Crashes under real traffic

**Apache/Nginx vhost (production)** — proper multi-worker setup:
```apache
<VirtualHost *:80>
    DocumentRoot /var/www/project/public
    <Directory /var/www/project/public>
        AllowOverride All
        Require all granted
    </Directory>
</VirtualHost>
```

**Key config for Laravel:**
- `DocumentRoot` must point to the **`public/`** folder (Laravel's entry point)
- `storage/` and `bootstrap/cache/` must be writable by the web server user (`www-data`)
- `.env` needs `APP_KEY` generated via `php artisan key:generate`
- SQLite databases must be writable by `www-data`
