#!/bin/sh
# Only needed on THIS sandbox box (no systemd): starts dockerd and lets Docker bridge traffic through the
# box's legacy iptables FORWARD DROP policy. Not needed on a normal Docker host. Idempotent.
set -eu
if ! sudo docker info >/dev/null 2>&1; then
  (sudo nohup dockerd > /tmp/dockerd.log 2>&1 &)
  for i in $(seq 1 30); do sudo docker info >/dev/null 2>&1 && break; sleep 1; done
fi
sudo iptables-legacy -C DOCKER-USER -i br-+ -j ACCEPT 2>/dev/null || sudo iptables-legacy -I DOCKER-USER -i br-+ -j ACCEPT
sudo iptables-legacy -C DOCKER-USER -o br-+ -j ACCEPT 2>/dev/null || sudo iptables-legacy -I DOCKER-USER -o br-+ -j ACCEPT
echo "docker daemon up, bridge forwarding allowed"
