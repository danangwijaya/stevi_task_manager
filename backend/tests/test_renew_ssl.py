import importlib.util
from datetime import datetime
from pathlib import Path

spec = importlib.util.spec_from_file_location("renew_ssl", Path(__file__).resolve().parents[1] / "scripts" / "renew_ssl.py")
renew_ssl = importlib.util.module_from_spec(spec)
spec.loader.exec_module(renew_ssl)


def test_parse_openssl_enddate_handles_double_and_single_digit_days():
    assert renew_ssl.parse_openssl_enddate("notAfter=Dec 20 22:40:10 2026 GMT\n") == datetime(2026, 12, 20, 22, 40, 10)
    assert renew_ssl.parse_openssl_enddate("notAfter=Feb  3 08:05:01 2027 GMT") == datetime(2027, 2, 3, 8, 5, 1)


def test_should_reload_nginx_only_when_disk_cert_is_newer_than_live_cert():
    old = datetime(2026, 12, 20, 22, 40, 10)
    new = datetime(2027, 2, 23, 21, 35, 0)
    assert renew_ssl.should_reload_nginx(old, new) is True
    assert renew_ssl.should_reload_nginx(old, old) is False


def test_certbot_command_uses_webroot_and_honours_dry_flag():
    live_cmd = renew_ssl.certbot_command("/srv/conf", "/srv/www", "geostevia.id", dry=False)
    assert "--webroot" in live_cmd and "/var/www/certbot" in live_cmd
    assert "--standalone" not in live_cmd and "--dry-run" not in live_cmd
    dry_cmd = renew_ssl.certbot_command("/srv/conf", "/srv/www", "geostevia.id", dry=True)
    assert "--dry-run" in dry_cmd
