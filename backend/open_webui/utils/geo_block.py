"""
Geo-blocking middleware for Open WebUI
Blocks all IPs except Vietnam and local networks

Enable via environment variable:
    ENABLE_GEO_BLOCK=true
    GEO_BLOCK_MESSAGE="Access denied. Vietnam IPs only."
"""

import os
import ipaddress
from typing import List, Set
from fastapi import Request
from fastapi.responses import JSONResponse
from starlette.middleware.base import BaseHTTPMiddleware

# Environment configuration
ENABLE_GEO_BLOCK = os.environ.get("ENABLE_GEO_BLOCK", "false").lower() == "true"
GEO_BLOCK_MESSAGE = os.environ.get("GEO_BLOCK_MESSAGE", "Access denied. Vietnam IPs only.")

# Local/Private networks (always allowed)
LOCAL_NETWORKS = [
    "10.0.0.0/8",
    "172.16.0.0/12",
    "192.168.0.0/16",
    "127.0.0.0/8",
    "::1/128",  # IPv6 localhost
    "fc00::/7",  # IPv6 private
    "fe80::/10",  # IPv6 link-local
]

# Vietnam IP ranges (major ISPs)
# Source: https://ipinfo.io/countries/vn
VIETNAM_IP_RANGES = [
    # VNPT
    "14.0.0.0/8",
    "42.112.0.0/13",
    "42.96.0.0/14",
    "113.160.0.0/11",
    "123.16.0.0/12",
    "171.224.0.0/11",
    # Viettel
    "27.64.0.0/12",
    "27.68.0.0/14",
    "58.186.0.0/15",
    "97.64.0.0/11",
    "171.248.0.0/13",
    # FPT
    "1.52.0.0/14",
    "1.54.0.0/15",
    "118.68.0.0/14",
    "118.70.0.0/15",
    # Mobifone
    "125.212.0.0/14",
    "125.235.0.0/16",
    # CMC
    "101.96.0.0/11",
    "103.1.208.0/21",
    # Others
    "115.72.0.0/13",
    "116.96.0.0/12",
    "183.80.0.0/14",
    "222.252.0.0/14",
    "103.0.0.0/8",  # Wide range for VN hosting
]

# Parse networks once at startup
_allowed_networks: List[ipaddress.IPv4Network | ipaddress.IPv6Network] = []

def _init_networks():
    """Initialize network objects from CIDR strings"""
    global _allowed_networks
    if _allowed_networks:
        return

    all_ranges = LOCAL_NETWORKS + VIETNAM_IP_RANGES
    for cidr in all_ranges:
        try:
            _allowed_networks.append(ipaddress.ip_network(cidr, strict=False))
        except ValueError:
            pass  # Skip invalid CIDR

_init_networks()


def is_ip_allowed(ip_str: str) -> bool:
    """Check if IP is in allowed ranges (Vietnam or local)"""
    if not ip_str:
        return False

    try:
        # Handle IPv4-mapped IPv6 (::ffff:192.168.1.1)
        if ip_str.startswith("::ffff:"):
            ip_str = ip_str[7:]

        ip = ipaddress.ip_address(ip_str)

        for network in _allowed_networks:
            if ip in network:
                return True
        return False
    except ValueError:
        return False


def get_client_ip(request: Request) -> str:
    """Extract real client IP from request headers"""
    # Check X-Forwarded-For first (from reverse proxy)
    forwarded = request.headers.get("X-Forwarded-For")
    if forwarded:
        # Take first IP (original client)
        return forwarded.split(",")[0].strip()

    # Check X-Real-IP
    real_ip = request.headers.get("X-Real-IP")
    if real_ip:
        return real_ip.strip()

    # Fallback to direct connection IP
    if request.client:
        return request.client.host

    return ""


class GeoBlockMiddleware(BaseHTTPMiddleware):
    """Middleware to block non-Vietnam IPs"""

    async def dispatch(self, request: Request, call_next):
        # Skip if geo-blocking disabled
        if not ENABLE_GEO_BLOCK:
            return await call_next(request)

        # Get client IP
        client_ip = get_client_ip(request)

        # Check if allowed
        if not is_ip_allowed(client_ip):
            return JSONResponse(
                status_code=403,
                content={
                    "detail": GEO_BLOCK_MESSAGE,
                    "blocked_ip": client_ip,
                }
            )

        return await call_next(request)
