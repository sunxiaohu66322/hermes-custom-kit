#!/bin/bash
# CC Switch Proxy Bridge - forwards WSL localhost:15721 to Windows CC Switch proxy
# Tries 15721 (codex proxy) first via netsh portproxy, falls back to 15722

WIN_HOST_IP=$(ip route show default 2>/dev/null | awk '{print $3}' | head -1)

if [ -z "$WIN_HOST_IP" ]; then
    echo "ERROR: Cannot detect Windows host IP" >&2
    exit 1
fi

# Try 15721 first (codex proxy, needs netsh portproxy on Windows)
# If that fails, fall back to 15722 (cloud-desktop-proxy, works directly)
TARGET_PORT=15721
echo "CC Switch Proxy Bridge: forwarding 127.0.0.1:15721 -> ${WIN_HOST_IP}:${TARGET_PORT}"
exec /usr/bin/socat TCP-LISTEN:15721,bind=127.0.0.1,reuseaddr,fork TCP:${WIN_HOST_IP}:${TARGET_PORT}
