#!/usr/bin/env bash
# Runs on the Oracle VM (Ubuntu 24.04), as root, from the unpacked bundle that
# deploy.ps1 copied there. Safe to run again: it rebuilds and restarts.
set -euo pipefail
cd "$(dirname "$0")"
public_ip=$1
host_name="${public_ip//./-}.sslip.io"   # a free DNS name, so TLS needs no domain

export DEBIAN_FRONTEND=noninteractive
cloud-init status --wait >/dev/null || true   # first boot holds the package lock
apt-get update -qq
apt-get install -qq -y g++ caddy >/dev/null

# Oracle's images reject everything but SSH in their own firewall too.
open_port() { iptables -C INPUT -p "$1" --dport "$2" -j ACCEPT 2>/dev/null || iptables -I INPUT -p "$1" --dport "$2" -j ACCEPT; }
open_port udp 7777
open_port tcp 80
open_port tcp 443
netfilter-persistent save >/dev/null

# The 1 GB micro machine needs swap to compile.
if [ "$(awk '/MemTotal/ {print $2}' /proc/meminfo)" -lt 2000000 ] && [ ! -e /swapfile ]; then
  fallocate -l 2G /swapfile
  chmod 600 /swapfile
  mkswap /swapfile >/dev/null
  swapon /swapfile
  echo '/swapfile none swap sw 0 0' >>/etc/fstab
fi

bash build.sh

systemctl stop gsf-server gsf-rooms 2>/dev/null || true
install -m 755 build/gsf_server build/package/bin/workerd /usr/local/bin/
install -d /opt/gsf
install -m 644 rooms.js rooms.capnp /opt/gsf/

cat >/etc/systemd/system/gsf-server.service <<'UNIT'
[Unit]
Description=Game sync dedicated server (UDP 7777)
After=network-online.target
Wants=network-online.target

[Service]
ExecStart=/usr/local/bin/gsf_server --port 7777 --players 5 --report
Restart=always
DynamicUser=yes

[Install]
WantedBy=multi-user.target
UNIT

cat >/etc/systemd/system/gsf-rooms.service <<'UNIT'
[Unit]
Description=Game sync card rooms (workerd, behind Caddy)
After=network-online.target
Wants=network-online.target

[Service]
ExecStart=/usr/local/bin/workerd serve --experimental --directory-path data=/var/lib/gsf-rooms /opt/gsf/rooms.capnp
Restart=always
DynamicUser=yes
StateDirectory=gsf-rooms

[Install]
WantedBy=multi-user.target
UNIT

printf '%s {\n\treverse_proxy 127.0.0.1:8787\n}\n' "$host_name" >/etc/caddy/Caddyfile

systemctl daemon-reload
systemctl enable --now gsf-server gsf-rooms caddy >/dev/null 2>&1
systemctl restart caddy
sleep 3
systemctl is-active gsf-server gsf-rooms caddy
echo "real-time server: $public_ip (UDP 7777)"
echo "card rooms:       wss://$host_name"
