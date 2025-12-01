from __future__ import annotations
import socket
import time
from typing import Dict, Any, List

from .utils import run_command, which_or_raise, current_os


# -------------------- PING --------------------
def ping(host: str, count: int = 4, timeout: int = 3) -> Dict[str, Any]:
    system = current_os()
    try:
        if system == "windows":
            ping_bin = which_or_raise(["ping"])  # usa ping do SO
            cmd = [ping_bin, "-n", str(count), "-w", str(timeout * 1000), host]
        else:
            ping_bin = which_or_raise(["ping"])  # linux/mac
            cmd = [ping_bin, "-c", str(count), "-W", str(timeout), "-n", host]
        rc, out, err = run_command(cmd, timeout=(count * (timeout + 1)))
        ok = rc == 0
        return {
            "type": "ping",
            "host": host,
            "ok": ok,
            "return_code": rc,
            "stdout": out.strip(),
            "stderr": err.strip(),
        }
    except FileNotFoundError as e:
        return {"type": "ping", "host": host, "ok": False, "error": str(e)}


# -------------------- TRACEROUTE --------------------
def traceroute(host: str, max_hops: int = 30, timeout: int = 3) -> Dict[str, Any]:
    system = current_os()
    try:
        if system == "windows":
            binpath = which_or_raise(["tracert"])  # Windows
            cmd = [binpath, "-d", "-h", str(max_hops), "-w", str(timeout * 1000), host]
        else:
            try:
                binpath = which_or_raise(["traceroute"])  # Linux/macOS
                cmd = [binpath, "-n", "-m", str(max_hops), host]
            except FileNotFoundError:
                binpath = which_or_raise(["tracepath"])
                cmd = [binpath, "-n", host]
        rc, out, err = run_command(cmd, timeout=max(30, max_hops * (timeout + 1)))
        ok = rc == 0 or ("tracepath" in cmd[0] and rc in (0, 1))
        return {
            "type": "traceroute",
            "host": host,
            "ok": ok,
            "return_code": rc,
            "stdout": out.strip(),
            "stderr": err.strip(),
        }
    except FileNotFoundError as e:
        return {"type": "traceroute", "host": host, "ok": False, "error": str(e)}


# -------------------- DNS --------------------
def dns_lookup(name: str, family: str = "both") -> Dict[str, Any]:
    families: List[int] = []
    if family == "ipv4":
        families = [socket.AF_INET]
    elif family == "ipv6":
        families = [socket.AF_INET6]
    else:
        families = [socket.AF_INET, socket.AF_INET6]

    addrs: List[str] = []
    errors: List[str] = []
    for fam in families:
        try:
            infos = socket.getaddrinfo(name, None, fam, socket.SOCK_STREAM)
            for info in infos:
                sockaddr = info[4]
                ip = sockaddr[0]
                if ip not in addrs:
                    addrs.append(ip)
        except Exception as e:
            errors.append(f"{fam}: {e}")

    rev_name = None
    if addrs:
        try:
            rev_name = socket.gethostbyaddr(addrs[0])[0]
        except Exception:
            rev_name = None

    return {
        "type": "dns",
        "name": name,
        "addresses": addrs,
        "reverse": rev_name,
        "ok": len(addrs) > 0,
        "errors": errors,
    }


# -------------------- HTTP --------------------
def http_check(url: str, timeout: int = 5, method: str = "GET") -> Dict[str, Any]:
    import requests

    t0 = time.perf_counter()
    try:
        resp = requests.request(method, url, timeout=timeout, allow_redirects=True)
        dt = time.perf_counter() - t0
        return {
            "type": "http",
            "url": url,
            "method": method,
            "status_code": resp.status_code,
            "elapsed_ms": int(dt * 1000),
            "final_url": str(resp.url),
            "redirects": [str(h.url) for h in resp.history],
            "headers": dict(resp.headers),
            "ok": 200 <= resp.status_code < 400,
        }
    except Exception as e:
        dt = time.perf_counter() - t0
        return {
            "type": "http",
            "url": url,
            "method": method,
            "ok": False,
            "error": str(e),
            "elapsed_ms": int(dt * 1000),
        }