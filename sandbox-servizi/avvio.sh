#!/bin/sh
# Primo processo della macchina "servizi": aspetta che l'host la prepari, poi lascia il posto a systemd.
# La preparazione (sandbox.PREPARE in sandbox.py) rende scrivibile il cgroup e toglie i mount di Docker
# da /etc/hosts, /etc/resolv.conf e /etc/hostname: così sono file normali, modificabili come su un server.
i=0
until test -w /sys/fs/cgroup/cgroup.procs && ! grep -q ' /etc/hosts ' /proc/self/mounts; do
    i=$((i + 1))
    [ "$i" -ge 300 ] && { echo "la macchina non è stata preparata dall'host" >&2; exit 1; }
    sleep 0.1
done
cp /usr/local/share/sandbox/hosts /etc/hosts
echo sandbox > /etc/hostname
: > /etc/resolv.conf
exec /sbin/init
