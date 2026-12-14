"""Who adlerOS answers at all (ADLEROS_NETWORKS: your tailnet, anyone,
or addresses), and the reverse proxies whose word on who's asking counts
(ADLEROS_TRUSTED_PROXIES). Those refused are logged once an hour each."""
import ipaddress
import os
import sys
import time

from core.settings import local_address



def trusted_proxies():
    """Who may tell adlerOS a visitor's real address and scheme (X-Real-IP,
    X-Forwarded-Proto): this machine (its own Tailscale address too, which a
    homelab's nginx comes from), and ADLEROS_TRUSTED_PROXIES (addresses or
    networks, comma-separated: your reverse proxy's, e.g. its Docker network)."""
    found = []
    for item in ["127.0.0.1", "::1", local_address(), *os.environ.get("ADLEROS_TRUSTED_PROXIES", "").replace(" ", ",").split(",")]:
        try:
            found.append(ipaddress.ip_network(item.strip(), strict=False))
        except ValueError:
            continue
    return found


TRUSTED_PROXIES = trusted_proxies()

TAILNET = ("100.64.0.0/10", "fd7a:115c:a1e0::/48")


def allowed_networks():
    """Who may use adlerOS (ADLEROS_NETWORKS): "tailscale" (your tailnet),
    addresses or networks, comma-separated; "anyone" or empty: whoever can
    reach this machine. This machine itself always may. Through a trusted
    proxy, it's the visitor it names that counts."""
    items = [i.strip().lower() for i in os.environ.get("ADLEROS_NETWORKS", "").replace(" ", ",").split(",") if i.strip()]
    if not items or "anyone" in items:
        return None
    found = [ipaddress.ip_network("127.0.0.0/8"), ipaddress.ip_network("::1/128")]
    try:
        found.append(ipaddress.ip_network(local_address()))  # its own address, as its health check asks
    except ValueError:
        pass  # a name, not an address
    for item in items:
        try:
            found += [ipaddress.ip_network(n) for n in TAILNET] if item == "tailscale" else [ipaddress.ip_network(item, strict=False)]
        except ValueError:
            print(f"ADLEROS_NETWORKS: {item!r} isn't an address or a network; skipped", file=sys.stderr, flush=True)
    return found


ALLOWED_NETWORKS = allowed_networks()
_refused = {}


def note_refused(address, via_proxy=False):
    """Logged once an hour per address, not once a request."""
    now = time.monotonic()
    if len(_refused) > 1000:
        _refused.clear()
    if now - _refused.get(address, -3600.0) >= 3600:
        _refused[address] = now
        print(f"{address} isn't on ADLEROS_NETWORKS: no answer", file=sys.stderr, flush=True)
        # Your proxy says a private address visited: most likely its Docker
        # network's gateway, which is what Tailscale makes every visitor look
        # like when its firewall rules come before Docker's (after a reboot).
        try:
            private = ipaddress.ip_address(address).is_private
        except ValueError:
            private = False
        if via_proxy and private:
            print("  (through your reverse proxy: if that's its Docker network's gateway, Tailscale is"
                  " hiding visitors' addresses; sudo tailscale set --snat-subnet-routes=false stops it)",
                  file=sys.stderr, flush=True)
