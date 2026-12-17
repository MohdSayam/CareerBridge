#!/usr/bin/env bash
# Run on a dedicated Linux TURN host after installing coturn.
set -euo pipefail
: "${TURN_HOST:?Set TURN_HOST to the public DNS name}"
: "${TURN_LOCAL_IP:?Set TURN_LOCAL_IP to the IPv4 address on this host}"
: "${TURN_PUBLIC_IP:?Set TURN_PUBLIC_IP to the public IPv4 address}"
: "${TURN_SHARED_SECRET:?Use the same random hex secret as the backend}"
[[ "$TURN_HOST" =~ ^[a-zA-Z0-9.-]+$ && "$TURN_SHARED_SECRET" =~ ^[0-9a-fA-F]{64,}$ ]] || exit 2
for address in "$TURN_LOCAL_IP" "$TURN_PUBLIC_IP"; do
    [[ "$address" =~ ^[0-9.]+$ ]] || exit 2
done
command -v turnserver >/dev/null
config=/etc/turnserver.conf
service=${TURN_SERVICE:-coturn}
group=${TURN_GROUP:-turnserver}
getent group "$group" >/dev/null
umask 077
temp=$(mktemp)
trap 'rm -f "$temp"' EXIT
external="$TURN_PUBLIC_IP"
if [[ "$TURN_LOCAL_IP" != "$TURN_PUBLIC_IP" ]]; then
    external="$external/$TURN_LOCAL_IP"
fi
cat >"$temp" <<EOF
listening-port=3478
listening-ip=$TURN_LOCAL_IP
relay-ip=$TURN_LOCAL_IP
external-ip=$external
realm=$TURN_HOST
use-auth-secret
static-auth-secret=$TURN_SHARED_SECRET
fingerprint
no-cli
no-multicast-peers
no-tls
no-dtls
min-port=49160
max-port=49260
denied-peer-ip=10.0.0.0-10.255.255.255
denied-peer-ip=127.0.0.0-127.255.255.255
denied-peer-ip=169.254.0.0-169.254.255.255
denied-peer-ip=172.16.0.0-172.31.255.255
denied-peer-ip=192.168.0.0-192.168.255.255
EOF
if [[ -f "$config" ]]; then
    cp -p "$config" "$config.backup.$(date +%s)"
fi
install -m 640 -g "$group" "$temp" "$config"
systemctl enable "$service"
systemctl restart "$service"
echo "TURN_URLS=turn:$TURN_HOST:3478?transport=udp,turn:$TURN_HOST:3478?transport=tcp"
