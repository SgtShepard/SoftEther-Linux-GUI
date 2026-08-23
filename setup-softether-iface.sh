#!/usr/bin/env bash
#
# Sets up the SoftEther VPN client's virtual adapter on Fedora:
#   - finds the interface (or use the name you pass in)
#   - disables IPv6 on it (persists across reboots)
#   - grabs an IPv4 lease via dhclient

set -e

if [ "$EUID" -ne 0 ]; then
    echo "Please run this with sudo." >&2
    exit 1
fi

IFACE="$1"

# Step 3: find the interface if not given explicitly
if [ -z "$IFACE" ]; then
    IFACE=$(ip -o link show | awk -F': ' '{print $2}' | grep '^vpn_' | head -n1)
    if [ -z "$IFACE" ]; then
        echo "No SoftEther interface (vpn_*) found." >&2
        echo "Make sure you've run AccountConnect in vpncmd first." >&2
        exit 1
    fi
    echo "Detected interface: $IFACE"
else
    if ! ip link show "$IFACE" &>/dev/null; then
        echo "Interface '$IFACE' not found." >&2
        exit 1
    fi
fi

# Step 4: disable IPv6 on the adapter persistently
echo "Disabling IPv6 on $IFACE..."
sysctl -w "net.ipv6.conf.${IFACE}.disable_ipv6=1" >/dev/null

SYSCTL_FILE="/etc/sysctl.d/99-vpn-noipv6.conf"
touch "$SYSCTL_FILE"
if ! grep -q "net.ipv6.conf.${IFACE}.disable_ipv6" "$SYSCTL_FILE"; then
    echo "net.ipv6.conf.${IFACE}.disable_ipv6 = 1" >> "$SYSCTL_FILE"
    sysctl --system >/dev/null
    echo "Persisted to $SYSCTL_FILE"
fi

# Step 5: make sure dhclient is installed
if ! command -v dhclient &>/dev/null; then
    echo "dhclient not found, installing dhcp-client..."
    dnf install -y dhcp-client
fi

# Step 6: Allow the interface through firewalld
if command -v firewall-cmd &>/dev/null && firewall-cmd --state &>/dev/null; then
    firewall-cmd --zone=trusted --add-interface="$IFACE" &>/dev/null || true
fi

# Step 7: Clean up any stuck dhclient process from a previous run
if pgrep -f "dhclient.*${IFACE}" &>/dev/null; then
    echo "Clearing stale dhclient process for $IFACE..."
    pkill -f "dhclient.*${IFACE}" || true
    rm -f /var/run/dhclient*.pid
    sleep 1
fi

echo "Requesting IPv4 lease on $IFACE..."
dhclient -4 "$IFACE"

echo
echo "Current state:"
ip -4 a show "$IFACE"

# Step 6: SoftEther's DHCP offer can include a "router" option that hijacks
# the default route to your local router, killing normal internet access.
# The VPN subnet route itself (e.g. 192.168.30.0/24) is unaffected

if ip route show default | grep -q "dev ${IFACE} "; then
    echo "Removing default route injected via $IFACE (your normal internet route is left alone)..."
    while ip route show default | grep -q "dev ${IFACE} "; do
        ip route del default dev "$IFACE" 2>/dev/null || break
    done
fi

if ! ip route show default | grep -qv "dev ${IFACE}"; then
    echo "Warning: no default route remains outside $IFACE — check 'ip route' manually." >&2
fi

echo
echo "Done. Final routing table:"
ip route show default
echo "Fixed ya goober"
