#!/usr/bin/env bash
set -Eeuo pipefail

REMOTE_USER="${REMOTE_USER:-root}"
REMOTE_HOST="${REMOTE_HOST:-168.144.92.215}"
APP_DIR="${APP_DIR:-/var/www/gulpac}"
SERVICE_NAME="${SERVICE_NAME:-gulpac}"
PORT="${PORT:-8011}"
SERVER_NAME="${SERVER_NAME:-$REMOTE_HOST}"
GUNICORN_WORKERS="${GUNICORN_WORKERS:-3}"
CLIENT_MAX_BODY_SIZE="${CLIENT_MAX_BODY_SIZE:-25M}"

# Public domain served on 80/443 with a Let's Encrypt certificate, in its own
# Nginx vhost. The PORT vhost above stays as a plain-HTTP fallback by IP.
# Set DOMAIN="" to deploy IP:PORT only and skip all TLS handling.
DOMAIN="${DOMAIN:-glupac.in}"
# Extra names the vhost answers to but that are NOT in the certificate.
# www.glupac.in is a Hostinger CDN CNAME that already 301s to the apex, so it
# does not resolve to this server and would fail an ACME HTTP-01 challenge.
# Repoint it to this host, then add it to CERT_DOMAINS to cover it with TLS.
DOMAIN_ALIASES="${DOMAIN_ALIASES:-www.glupac.in}"
CERT_DOMAINS="${CERT_DOMAINS:-$DOMAIN}"
CERTBOT_EMAIL="${CERTBOT_EMAIL:-}"
ENABLE_SSL="${ENABLE_SSL:-true}"
HSTS_SECONDS="${HSTS_SECONDS:-31536000}"

build_allowed_hosts() {
  local hosts=""
  local name
  for name in $DOMAIN ${DOMAIN_ALIASES//,/ } $SERVER_NAME 127.0.0.1 localhost; do
    [[ -n "$name" ]] || continue
    case ",$hosts," in
      *",$name,"*) continue ;;
    esac
    hosts="${hosts:+$hosts,}$name"
  done
  printf '%s' "$hosts"
}

DJANGO_ALLOWED_HOSTS="${DJANGO_ALLOWED_HOSTS:-$(build_allowed_hosts)}"

REMOTE="${REMOTE_USER}@${REMOTE_HOST}"
ARCHIVE_NAME="gulpac-deploy.tar.gz"
REMOTE_ARCHIVE="/tmp/${ARCHIVE_NAME}"
LOCAL_ARCHIVE="$(mktemp -t gulpac-deploy.XXXXXX.tar.gz)"

cleanup() {
  rm -f "$LOCAL_ARCHIVE"
}
trap cleanup EXIT

require_cmd() {
  if ! command -v "$1" >/dev/null 2>&1; then
    echo "Missing required command: $1" >&2
    exit 1
  fi
}

quote_remote() {
  printf "%q" "$1"
}

ROOT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
cd "$ROOT_DIR"

require_cmd ssh
require_cmd scp
require_cmd tar

echo "Packaging project from $ROOT_DIR"
tar \
  --exclude-vcs \
  --exclude='./.git' \
  --exclude='*/.git' \
  --exclude='./.agents' \
  --exclude='*/.agents' \
  --exclude='./.codex' \
  --exclude='*/.codex' \
  --exclude='./.venv' \
  --exclude='./venv' \
  --exclude='./node_modules' \
  --exclude='./db.sqlite3' \
  --exclude='./media' \
  --exclude='./staticfiles' \
  --exclude='./.env' \
  --exclude='__pycache__' \
  --exclude='*.pyc' \
  --exclude='./.pytest_cache' \
  --exclude='./.ruff_cache' \
  -czf "$LOCAL_ARCHIVE" .

echo "Uploading archive to $REMOTE:$REMOTE_ARCHIVE"
scp "$LOCAL_ARCHIVE" "$REMOTE:$REMOTE_ARCHIVE"

echo "Deploying on $REMOTE"
ssh "$REMOTE" \
  "APP_DIR=$(quote_remote "$APP_DIR") SERVICE_NAME=$(quote_remote "$SERVICE_NAME") PORT=$(quote_remote "$PORT") SERVER_NAME=$(quote_remote "$SERVER_NAME") DJANGO_ALLOWED_HOSTS=$(quote_remote "$DJANGO_ALLOWED_HOSTS") GUNICORN_WORKERS=$(quote_remote "$GUNICORN_WORKERS") CLIENT_MAX_BODY_SIZE=$(quote_remote "$CLIENT_MAX_BODY_SIZE") REMOTE_ARCHIVE=$(quote_remote "$REMOTE_ARCHIVE") DOMAIN=$(quote_remote "$DOMAIN") DOMAIN_ALIASES=$(quote_remote "$DOMAIN_ALIASES") CERT_DOMAINS=$(quote_remote "$CERT_DOMAINS") CERTBOT_EMAIL=$(quote_remote "$CERTBOT_EMAIL") ENABLE_SSL=$(quote_remote "$ENABLE_SSL") HSTS_SECONDS=$(quote_remote "$HSTS_SECONDS") bash -s" <<'REMOTE_SCRIPT'
set -Eeuo pipefail

if [[ "$(id -u)" -eq 0 ]]; then
  SUDO=""
else
  SUDO="sudo"
fi

case "$APP_DIR" in
  /opt/*|/srv/*|/var/www/*) ;;
  *)
    echo "Refusing to deploy outside /opt, /srv, or /var/www: $APP_DIR" >&2
    exit 1
    ;;
esac

ensure_env_value() {
  local key="$1"
  local value="$2"
  local file="$APP_DIR/.env"

  if $SUDO grep -q "^${key}=" "$file"; then
    $SUDO sed -i "s|^${key}=.*|${key}=${value}|" "$file"
  else
    echo "${key}=${value}" | $SUDO tee -a "$file" >/dev/null
  fi
}

stop_legacy_runserver() {
  if ! command -v ss >/dev/null 2>&1; then
    return
  fi

  local pids
  pids="$(ss -ltnp "sport = :${PORT}" 2>/dev/null | sed -n 's/.*pid=\([0-9]\+\).*/\1/p' | sort -u)"
  for pid in $pids; do
    local cmdline
    cmdline="$(tr '\0' ' ' < "/proc/${pid}/cmdline" 2>/dev/null || true)"
    if [[ "$cmdline" == *"manage.py runserver"* ]]; then
      echo "Stopping legacy runserver process $pid"
      $SUDO kill "$pid"
    fi
  done
}

export DEBIAN_FRONTEND=noninteractive

echo "Installing required system packages"
$SUDO apt-get update
$SUDO apt-get install -y nginx python3-venv python3-pip build-essential curl
if ! command -v npm >/dev/null 2>&1; then
  $SUDO apt-get install -y nodejs npm
fi

echo "Preparing app directory: $APP_DIR"
$SUDO mkdir -p "$APP_DIR"
$SUDO find "$APP_DIR" -mindepth 1 -maxdepth 1 \
  ! -name '.env' \
  ! -name 'db.sqlite3' \
  ! -name 'media' \
  ! -name '.venv' \
  -exec rm -rf {} +

echo "Unpacking project"
$SUDO tar --no-same-owner -xzf "$REMOTE_ARCHIVE" -C "$APP_DIR"
$SUDO mkdir -p "$APP_DIR/media" "$APP_DIR/staticfiles"
# ponytail: media is persisted between deploys; normalize perms so nginx can always read uploads.
$SUDO chown -R root:www-data "$APP_DIR/media"
$SUDO find "$APP_DIR/media" -type d -exec chmod 750 {} +
$SUDO find "$APP_DIR/media" -type f -exec chmod 640 {} +

CSRF_ORIGINS="http://${SERVER_NAME}:${PORT},https://${SERVER_NAME}:${PORT},http://127.0.0.1:${PORT},http://localhost:${PORT}"
for csrf_name in $DOMAIN ${DOMAIN_ALIASES//,/ }; do
  [[ -n "$csrf_name" ]] || continue
  CSRF_ORIGINS="https://${csrf_name},http://${csrf_name},${CSRF_ORIGINS}"
done

if [[ ! -f "$APP_DIR/.env" ]]; then
  echo "Creating production .env"
  SECRET="$($SUDO python3 -c 'import secrets; print(secrets.token_urlsafe(64))')"
  $SUDO tee "$APP_DIR/.env" >/dev/null <<EOF
DEBUG=False
SECRET_KEY=$SECRET
ALLOWED_HOSTS=$DJANGO_ALLOWED_HOSTS
CSRF_TRUSTED_ORIGINS=$CSRF_ORIGINS
CSRF_TRUSTED_ORIGIN_PORTS=$PORT
DATABASE_URL=sqlite:///$APP_DIR/db.sqlite3
EOF
  $SUDO chmod 600 "$APP_DIR/.env"
else
  echo "Updating existing .env"
  ensure_env_value "DEBUG" "False"
  ensure_env_value "ALLOWED_HOSTS" "$DJANGO_ALLOWED_HOSTS"
  ensure_env_value "CSRF_TRUSTED_ORIGINS" "$CSRF_ORIGINS"
  ensure_env_value "CSRF_TRUSTED_ORIGIN_PORTS" "$PORT"
  if ! $SUDO grep -q '^SECRET_KEY=' "$APP_DIR/.env"; then
    SECRET="$($SUDO python3 -c 'import secrets; print(secrets.token_urlsafe(64))')"
    ensure_env_value "SECRET_KEY" "$SECRET"
  fi
  if ! $SUDO grep -q '^DATABASE_URL=' "$APP_DIR/.env"; then
    ensure_env_value "DATABASE_URL" "sqlite:///$APP_DIR/db.sqlite3"
  fi
fi

# HSTS is only safe once the domain genuinely terminates TLS.
if [[ -n "$DOMAIN" && "$ENABLE_SSL" == "true" ]]; then
  ensure_env_value "SECURE_HSTS_SECONDS" "$HSTS_SECONDS"
else
  ensure_env_value "SECURE_HSTS_SECONDS" "0"
fi

echo "Installing Python dependencies"
if [[ ! -x "$APP_DIR/.venv/bin/python" ]]; then
  $SUDO python3 -m venv "$APP_DIR/.venv"
fi

cd "$APP_DIR"
$SUDO "$APP_DIR/.venv/bin/python" -m pip install --upgrade pip
$SUDO "$APP_DIR/.venv/bin/pip" install -r requirements.txt

echo "Installing Node dependencies and building assets"
$SUDO npm install
$SUDO npm run build

echo "Running migrations"
$SUDO "$APP_DIR/.venv/bin/python" manage.py migrate --noinput

echo "Collecting static files"
$SUDO "$APP_DIR/.venv/bin/python" manage.py collectstatic --noinput --clear --ignore 'src/*'

echo "Writing systemd service"
$SUDO tee "/etc/systemd/system/${SERVICE_NAME}.service" >/dev/null <<EOF
[Unit]
Description=Gulpac Django app
After=network.target

[Service]
User=root
Group=www-data
WorkingDirectory=$APP_DIR
EnvironmentFile=$APP_DIR/.env
UMask=0007
ExecStart=$APP_DIR/.venv/bin/gunicorn --workers $GUNICORN_WORKERS --bind unix:/run/${SERVICE_NAME}.sock --umask 007 --access-logfile - --error-logfile - config.wsgi:application
Restart=always
RestartSec=3

[Install]
WantedBy=multi-user.target
EOF

echo "Writing Nginx site on port $PORT"
$SUDO tee "/etc/nginx/sites-available/${SERVICE_NAME}" >/dev/null <<EOF
server {
    listen $PORT;
    listen [::]:$PORT;
    server_name $SERVER_NAME _;

    client_max_body_size $CLIENT_MAX_BODY_SIZE;

    location /static/ {
        alias $APP_DIR/staticfiles/;
        access_log off;
        expires 30d;
    }

    location /media/ {
        alias $APP_DIR/media/;
        access_log off;
        expires 30d;
    }

    location / {
        proxy_set_header Host \$host;
        proxy_set_header X-Real-IP \$remote_addr;
        proxy_set_header X-Forwarded-For \$proxy_add_x_forwarded_for;
        proxy_set_header X-Forwarded-Proto \$scheme;
        proxy_redirect off;
        proxy_pass http://unix:/run/${SERVICE_NAME}.sock;
    }
}
EOF

$SUDO ln -sf "/etc/nginx/sites-available/${SERVICE_NAME}" "/etc/nginx/sites-enabled/${SERVICE_NAME}"

# --- Public domain vhost on 80/443 -----------------------------------------
# Kept in its own file named after the domain (matching the other sites on this
# box) and regenerated from scratch each deploy, so the TLS config is
# reproducible rather than depending on Certbot's in-place edits surviving.
DOMAIN_NAMES="$(echo $DOMAIN ${DOMAIN_ALIASES//,/ } | tr -s ' ')"

domain_locations() {
  cat <<EOF
    client_max_body_size $CLIENT_MAX_BODY_SIZE;

    location /static/ {
        alias $APP_DIR/staticfiles/;
        access_log off;
        expires 30d;
    }

    location /media/ {
        alias $APP_DIR/media/;
        access_log off;
        expires 30d;
    }

    location / {
        proxy_set_header Host \$host;
        proxy_set_header X-Real-IP \$remote_addr;
        proxy_set_header X-Forwarded-For \$proxy_add_x_forwarded_for;
        proxy_set_header X-Forwarded-Proto \$scheme;
        proxy_redirect off;
        proxy_pass http://unix:/run/${SERVICE_NAME}.sock;
    }
EOF
}

write_domain_vhost() {
  local mode="$1"
  local locations
  locations="$(domain_locations)"

  # These are dropped in by Certbot; only reference them once they exist so a
  # first-time deploy on a clean box still passes `nginx -t`.
  local ssl_extra=""
  if [[ -f /etc/letsencrypt/options-ssl-nginx.conf ]]; then
    ssl_extra="    include /etc/letsencrypt/options-ssl-nginx.conf;"
  fi
  if [[ -f /etc/letsencrypt/ssl-dhparams.pem ]]; then
    ssl_extra="${ssl_extra:+$ssl_extra
}    ssl_dhparam /etc/letsencrypt/ssl-dhparams.pem;"
  fi

  if [[ "$mode" == "https" ]]; then
    $SUDO tee "/etc/nginx/sites-available/${DOMAIN}" >/dev/null <<EOF
server {
    listen 80;
    listen [::]:80;
    server_name $DOMAIN_NAMES;

    location /.well-known/acme-challenge/ {
        root /var/www/certbot;
    }

    location / {
        return 301 https://\$host\$request_uri;
    }
}

server {
    listen 443 ssl http2;
    listen [::]:443 ssl http2;
    server_name $DOMAIN_NAMES;

    ssl_certificate /etc/letsencrypt/live/${DOMAIN}/fullchain.pem;
    ssl_certificate_key /etc/letsencrypt/live/${DOMAIN}/privkey.pem;
$ssl_extra

$locations
}
EOF
  else
    $SUDO tee "/etc/nginx/sites-available/${DOMAIN}" >/dev/null <<EOF
server {
    listen 80;
    listen [::]:80;
    server_name $DOMAIN_NAMES;

    location /.well-known/acme-challenge/ {
        root /var/www/certbot;
    }

$locations
}
EOF
  fi
  $SUDO ln -sf "/etc/nginx/sites-available/${DOMAIN}" "/etc/nginx/sites-enabled/${DOMAIN}"
}

if [[ -n "$DOMAIN" ]]; then
  echo "Writing Nginx vhost for $DOMAIN_NAMES"
  $SUDO mkdir -p /var/www/certbot
  if [[ -d "/etc/letsencrypt/live/${DOMAIN}" ]]; then
    write_domain_vhost https
  else
    # No certificate yet: serve plain HTTP so the ACME challenge can succeed.
    write_domain_vhost http
  fi
fi

echo "Restarting services"
stop_legacy_runserver
$SUDO systemctl daemon-reload
$SUDO systemctl enable --now "$SERVICE_NAME"
$SUDO systemctl restart "$SERVICE_NAME"
$SUDO nginx -t
$SUDO systemctl enable --now nginx
# Reload, not restart: this host serves several other sites from the same Nginx.
$SUDO systemctl reload nginx

echo "Opening firewall port $PORT"
if command -v ufw >/dev/null 2>&1; then
  $SUDO ufw allow "${PORT}/tcp" comment "$SERVICE_NAME" >/dev/null 2>&1 || true
  if [[ -n "$DOMAIN" ]]; then
    $SUDO ufw allow 80/tcp comment "http" >/dev/null 2>&1 || true
    $SUDO ufw allow 443/tcp comment "https" >/dev/null 2>&1 || true
  fi
else
  echo "UFW not installed; check cloud firewall rules if the port is closed"
fi

if [[ -n "$DOMAIN" && "$ENABLE_SSL" == "true" && ! -d "/etc/letsencrypt/live/${DOMAIN}" ]]; then
  echo "Requesting Let's Encrypt certificate for $CERT_DOMAINS"
  if ! command -v certbot >/dev/null 2>&1; then
    $SUDO apt-get install -y certbot
  fi
  CERTBOT_ARGS=()
  for cert_name in ${CERT_DOMAINS//,/ }; do
    CERTBOT_ARGS+=(-d "$cert_name")
  done
  if [[ -n "$CERTBOT_EMAIL" ]]; then
    CERTBOT_ARGS+=(--email "$CERTBOT_EMAIL")
  else
    CERTBOT_ARGS+=(--register-unsafely-without-email)
  fi
  $SUDO certbot certonly --webroot -w /var/www/certbot \
    --cert-name "$DOMAIN" --non-interactive --agree-tos \
    --keep-until-expiring "${CERTBOT_ARGS[@]}"
fi

if [[ -n "$DOMAIN" && -d "/etc/letsencrypt/live/${DOMAIN}" ]]; then
  echo "Enabling TLS vhost for $DOMAIN"
  write_domain_vhost https
  $SUDO nginx -t
  $SUDO systemctl reload nginx
fi

echo "Verifying deployment"
$SUDO "$APP_DIR/.venv/bin/python" manage.py check --deploy || true
$SUDO "$APP_DIR/.venv/bin/python" manage.py check
curl -fsS --max-time 15 -o /dev/null "http://127.0.0.1:${PORT}"
systemctl is-active --quiet "$SERVICE_NAME"
systemctl is-active --quiet nginx

if [[ -n "$DOMAIN" && -d "/etc/letsencrypt/live/${DOMAIN}" ]]; then
  curl -fsS --max-time 20 -o /dev/null "https://${DOMAIN}/"
  echo "Deployment complete: https://${DOMAIN}/"
elif [[ -n "$DOMAIN" ]]; then
  curl -fsS --max-time 20 -o /dev/null "http://${DOMAIN}/"
  echo "Deployment complete: http://${DOMAIN}/ (no TLS)"
else
  echo "Deployment complete: http://$SERVER_NAME:$PORT"
fi
REMOTE_SCRIPT

if [[ -n "$DOMAIN" && "$ENABLE_SSL" == "true" ]]; then
  PUBLIC_URL="https://${DOMAIN}/"
elif [[ -n "$DOMAIN" ]]; then
  PUBLIC_URL="http://${DOMAIN}/"
else
  PUBLIC_URL="http://${SERVER_NAME}:${PORT}"
fi

echo "Checking public URL: $PUBLIC_URL"
if command -v curl >/dev/null 2>&1; then
  if curl -fsS --max-time 15 -o /dev/null "$PUBLIC_URL"; then
    echo "Public URL responded successfully"
  else
    echo "Public URL check failed; server deploy completed, but DNS/firewall may need attention" >&2
    exit 1
  fi
else
  echo "curl is not installed locally; skipping public URL check"
fi

echo "Done: $PUBLIC_URL"
