"""Automatic Let's Encrypt SSL renewal via webroot + zero-downtime Nginx reload (cron on the VPS host).

    python3 renew_ssl.py            renew if due (<30 days), reload geoai_frontend only on change, verify live HTTPS
    python3 renew_ssl.py --dry      run certbot --dry-run against staging without touching live certs or reloading nginx

Runs certbot/certbot:latest against ~/app/stevi/certbot/{conf,www} using --webroot -w /var/www/certbot, which geoai_frontend
serves on port 80 (/.well-known/acme-challenge/). No container is stopped. When the certificate on disk is newer than what
nginx currently serves on 127.0.0.1:443, `nginx -t` is checked first and `nginx -s reload` swaps the certificate in memory.
Telegram notifications go out when a certificate is renewed, when <20 days remain, or when any step fails.
"""
import os
import re
import subprocess
import sys
import urllib.parse
import urllib.request
from datetime import datetime, timedelta, timezone

HOME = os.path.expanduser("~")
STEVI_DIR = os.path.join(HOME, "app", "stevi")
CONF_DIR = os.path.join(STEVI_DIR, "certbot", "conf")
WWW_DIR = os.path.join(STEVI_DIR, "certbot", "www")
MONITOR_ENV = os.path.join(HOME, ".geostevia_monitor.env")
CERT_NAME = "geostevia.id"
FRONTEND_CONTAINER = "geoai_frontend"
CERTBOT_IMAGE = "certbot/certbot:latest"
WARN_DAYS = 20
WIB = timezone(timedelta(hours=7))


def read_env(path):
    env = {}
    if os.path.exists(path):
        with open(path) as f:
            for line in f:
                if "=" in line and not line.lstrip().startswith("#"):
                    k, v = line.strip().split("=", 1)
                    env[k] = v
    return env


def notify(text):
    env = read_env(MONITOR_ENV)
    if not env.get("TELEGRAM_BOT_TOKEN") or not env.get("TELEGRAM_CHAT_ID"):
        print("(no Telegram credentials)", text)
        return
    data = urllib.parse.urlencode({"chat_id": env["TELEGRAM_CHAT_ID"], "text": text[:3900]}).encode()
    try:
        urllib.request.urlopen(
            urllib.request.Request(f"https://api.telegram.org/bot{env['TELEGRAM_BOT_TOKEN']}/sendMessage", data=data),
            timeout=30,
        )
    except Exception as exc:
        print("telegram failed:", exc, file=sys.stderr)


def parse_openssl_enddate(text):
    """Parses `notAfter=Dec 20 22:40:10 2026 GMT` (or extra spaces on single-digit days) into naive UTC datetime."""
    for line in (text or "").splitlines():
        if line.strip().startswith("notAfter="):
            raw = re.sub(r"\s+", " ", line.split("=", 1)[1].strip())
            return datetime.strptime(raw, "%b %d %H:%M:%S %Y GMT")
    raise ValueError(f"notAfter tidak ditemukan pada keluaran openssl: {text!r}")


def live_expiry(host=CERT_NAME, connect="127.0.0.1:443"):
    pem = subprocess.run(
        ["openssl", "s_client", "-servername", host, "-connect", connect],
        input="",
        capture_output=True,
        text=True,
        timeout=15,
    ).stdout
    end = subprocess.run(
        ["openssl", "x509", "-noout", "-enddate"],
        input=pem,
        capture_output=True,
        text=True,
        timeout=10,
        check=True,
    ).stdout
    return parse_openssl_enddate(end)


def container_disk_expiry(container=FRONTEND_CONTAINER, cert_path=f"/etc/letsencrypt/live/{CERT_NAME}/fullchain.pem"):
    pem = subprocess.run(
        ["docker", "exec", container, "cat", cert_path],
        capture_output=True,
        text=True,
        timeout=15,
        check=True,
    ).stdout
    end = subprocess.run(
        ["openssl", "x509", "-noout", "-enddate"],
        input=pem,
        capture_output=True,
        text=True,
        timeout=10,
        check=True,
    ).stdout
    return parse_openssl_enddate(end)


def certbot_command(conf_dir=CONF_DIR, www_dir=WWW_DIR, cert_name=CERT_NAME, dry=False):
    cmd = [
        "docker", "run", "--rm",
        "-v", f"{conf_dir}:/etc/letsencrypt",
        "-v", f"{www_dir}:/var/www/certbot",
        CERTBOT_IMAGE,
        "renew",
        "--cert-name", cert_name,
        "--webroot", "-w", "/var/www/certbot",
    ]
    if dry:
        cmd.append("--dry-run")
    return cmd


def should_reload_nginx(live_exp, disk_exp):
    """Reload whenever the certificate file inside geoai_frontend expires later than what Nginx currently serves in memory."""
    return disk_exp > live_exp + timedelta(minutes=1)


def reload_and_verify():
    subprocess.run(["docker", "exec", FRONTEND_CONTAINER, "nginx", "-t"], check=True, capture_output=True, text=True, timeout=30)
    subprocess.run(["docker", "exec", FRONTEND_CONTAINER, "nginx", "-s", "reload"], check=True, capture_output=True, text=True, timeout=30)
    code = subprocess.run(
        ["curl", "-sk", "-m", "15", "-H", f"Host: {CERT_NAME}", "-o", "/dev/null", "-w", "%{http_code}", "https://127.0.0.1/api/v1/health"],
        capture_output=True,
        text=True,
        timeout=20,
    ).stdout.strip()
    if code != "200":
        raise RuntimeError(f"healthcheck HTTPS mengembalikan {code} setelah reload nginx")


def run_renewal(dry=False):
    now = datetime.now(timezone.utc).replace(tzinfo=None)
    before_live = live_expiry()
    cmd = certbot_command(dry=dry)
    res = subprocess.run(cmd, capture_output=True, text=True, timeout=600)
    if res.returncode != 0:
        tail = (res.stderr or res.stdout or "")[-400:]
        raise RuntimeError(f"certbot keluar dengan kode {res.returncode}: {tail}")

    if dry:
        days = (before_live - now).total_seconds() / 86400
        print(f"{datetime.now(WIB).strftime('%F %T WIB')} dry-run OK | live notAfter={before_live} UTC ({days:.1f} hari lagi)")
        return

    disk_exp = container_disk_expiry()
    reloaded = False
    if should_reload_nginx(before_live, disk_exp):
        reload_and_verify()
        reloaded = True

    after_live = live_expiry()
    days_left = (after_live - now).total_seconds() / 86400
    stamp = datetime.now(WIB).strftime("%F %T WIB")
    print(f"{stamp} ok | reloaded={reloaded} | live notAfter={after_live} UTC ({days_left:.1f} hari lagi)")

    if reloaded:
        notify(
            f"GEOSTEVIA SSL diperbarui OK ({datetime.now(WIB).strftime('%d %b %H:%M WIB')})\n"
            f"Domain: {CERT_NAME}\n"
            f"Berlaku s.d.: {after_live.strftime('%Y-%m-%d %H:%M UTC')} ({days_left:.0f} hari)\n"
            f"Nginx direload tanpa downtime & /api/v1/health 200 OK."
        )
    elif days_left < WARN_DAYS:
        notify(
            f"GEOSTEVIA SSL PERLU DICEK: masa berlaku {CERT_NAME} tinggal {days_left:.1f} hari "
            f"(berakhir {after_live.strftime('%Y-%m-%d %H:%M UTC')}), namun sertifikat belum berganti."
        )
        sys.exit(1)


if __name__ == "__main__":
    try:
        run_renewal(dry="--dry" in sys.argv)
    except SystemExit:
        raise
    except Exception as exc:
        msg = f"GEOSTEVIA perpanjangan SSL GAGAL: {type(exc).__name__}: {str(exc)[:350]}"
        print(msg, file=sys.stderr)
        if "--dry" not in sys.argv:
            notify(msg)
        sys.exit(1)
