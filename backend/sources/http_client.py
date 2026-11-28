"""Shared HTTP session pooling, ASCII CA bundle, conditional cache, and SSRF guard."""
import hashlib
import ipaddress
import os
import shutil
import socket
import sys
import threading
import time
from urllib.parse import urlparse

import certifi
import requests
from requests.adapters import HTTPAdapter
from urllib3.util.retry import Retry

from ..config import DATA_DIR, REQUEST_TIMEOUT, USER_AGENT

_lock = threading.Lock()
_session = None
_ca_bundle_path = None
_feed_cache = {}
_IMG_CACHE_DIR = os.path.join(DATA_DIR, "img_cache")
_IMG_CACHE_TTL = 86400  # 24 hours


def _is_ascii(path: str) -> bool:
    try:
        path.encode("ascii")
        return True
    except UnicodeEncodeError:
        return False


def ascii_ca_bundle() -> str:
    """Return an ASCII-safe CA bundle path so libcurl works with non-ASCII user dirs."""
    global _ca_bundle_path
    with _lock:
        if _ca_bundle_path and os.path.exists(_ca_bundle_path):
            return _ca_bundle_path
        src = certifi.where()
        if _is_ascii(src):
            _ca_bundle_path = src
            return src
        candidates = [
            os.path.join(os.environ.get("PUBLIC", r"C:\Users\Public"), "aura-radar"),
            os.path.join(os.environ.get("ProgramData", r"C:\ProgramData"), "aura-radar"),
            os.path.dirname(sys.executable),
        ]
        for folder in candidates:
            if not folder or not _is_ascii(folder):
                continue
            try:
                os.makedirs(folder, exist_ok=True)
                dst = os.path.join(folder, "cacert.pem")
                if not os.path.exists(dst) or os.path.getsize(dst) != os.path.getsize(src):
                    shutil.copy2(src, dst)
                _ca_bundle_path = dst
                return dst
            except OSError:
                continue
        _ca_bundle_path = src
        return src


def get_session() -> requests.Session:
    """Return a shared, thread-safe requests.Session with connection pooling and retries."""
    global _session
    with _lock:
        if _session is not None:
            return _session
        s = requests.Session()
        s.headers.update({"User-Agent": USER_AGENT})
        retry = Retry(
            total=2,
            connect=2,
            read=1,
            status=2,
            backoff_factor=0.6,
            status_forcelist=(429, 500, 502, 503, 504),
            allowed_methods=("GET", "POST"),
            raise_on_status=False,
        )
        adapter = HTTPAdapter(pool_connections=16, pool_maxsize=32, max_retries=retry)
        s.mount("https://", adapter)
        s.mount("http://", adapter)
        _session = s
        return _session


def fetch_cached(url: str, timeout: int = REQUEST_TIMEOUT) -> bytes:
    """GET URL using conditional ETag / Last-Modified headers when cached."""
    session = get_session()
    with _lock:
        cached = _feed_cache.get(url)
    headers = {}
    if cached:
        if cached.get("etag"):
            headers["If-None-Match"] = cached["etag"]
        if cached.get("last_modified"):
            headers["If-Modified-Since"] = cached["last_modified"]
    resp = session.get(url, headers=headers, timeout=timeout)
    if resp.status_code == 304 and cached:
        return cached["content"]
    resp.raise_for_status()
    content = resp.content
    with _lock:
        _feed_cache[url] = {
            "etag": resp.headers.get("ETag", ""),
            "last_modified": resp.headers.get("Last-Modified", ""),
            "content": content,
        }
    return content


_BLOCKED_NETS = (
    ipaddress.ip_network("0.0.0.0/8"),
    ipaddress.ip_network("10.0.0.0/8"),
    ipaddress.ip_network("100.64.0.0/10"),
    ipaddress.ip_network("127.0.0.0/8"),
    ipaddress.ip_network("169.254.0.0/16"),
    ipaddress.ip_network("172.16.0.0/12"),
    ipaddress.ip_network("192.168.0.0/16"),
    ipaddress.ip_network("::/128"),
    ipaddress.ip_network("::1/128"),
    ipaddress.ip_network("fc00::/7"),
    ipaddress.ip_network("fe80::/10"),
)


def is_safe_public_url(url: str) -> bool:
    """Reject non-http(s), localhost, and private/link-local/loopback IPs (SSRF guard)."""
    try:
        parsed = urlparse(url)
    except ValueError:
        return False
    if parsed.scheme not in ("http", "https") or not parsed.hostname:
        return False
    host = parsed.hostname.lower()
    if host in ("localhost", "localhost.localdomain") or host.endswith(".local"):
        return False
    try:
        infos = socket.getaddrinfo(host, parsed.port or (443 if parsed.scheme == "https" else 80),
                                   type=socket.SOCK_STREAM)
    except OSError:
        return False
    if not infos:
        return False
    for info in infos:
        ip_str = info[4][0].split("%")[0]
        try:
            ip = ipaddress.ip_address(ip_str)
        except ValueError:
            return False
        if ip.is_loopback or ip.is_link_local or ip.is_multicast or ip.is_unspecified:
            return False
        if any(ip in net for net in _BLOCKED_NETS):
            return False
    return True


def read_cached_image(url: str):
    """Return (bytes, content_type) from disk cache if fresh, else None."""
    key = hashlib.sha256(url.encode("utf-8")).hexdigest()[:32]
    data_path = os.path.join(_IMG_CACHE_DIR, f"{key}.bin")
    meta_path = os.path.join(_IMG_CACHE_DIR, f"{key}.ctype")
    try:
        if not (os.path.exists(data_path) and os.path.exists(meta_path)):
            return None
        if time.time() - os.path.getmtime(data_path) > _IMG_CACHE_TTL:
            return None
        with open(meta_path, "r", encoding="utf-8") as mf:
            ctype = mf.read().strip()
        with open(data_path, "rb") as df:
            return df.read(), ctype
    except OSError:
        return None


def write_cached_image(url: str, data: bytes, content_type: str) -> None:
    """Persist fetched proxy image to local disk cache."""
    key = hashlib.sha256(url.encode("utf-8")).hexdigest()[:32]
    try:
        os.makedirs(_IMG_CACHE_DIR, exist_ok=True)
        with open(os.path.join(_IMG_CACHE_DIR, f"{key}.bin"), "wb") as df:
            df.write(data)
        with open(os.path.join(_IMG_CACHE_DIR, f"{key}.ctype"), "w", encoding="utf-8") as mf:
            mf.write(content_type)
    except OSError:
        pass
