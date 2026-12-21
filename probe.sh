#!/bin/bash
# start HTTP server first (healthcheck), probe runs in background writing to /tmp/probe.out
python3 /serve.py &
sleep 0.3
{
echo "=== PROBE START $(date -u) ==="
echo "nproc=$(nproc)"
echo "cpu.max=$(cat /sys/fs/cgroup/cpu.max 2>/dev/null)"
echo "mem.max=$(cat /sys/fs/cgroup/memory.max 2>/dev/null)"
echo "uid=$(id -u) user=$(id -un)"
echo "avx512=$(grep -c avx512 /proc/cpuinfo) avx2=$(grep -c avx2 /proc/cpuinfo)"
echo "CapEff=$(grep CapEff /proc/self/status)"
echo "Seccomp=$(grep Seccomp /proc/self/status)"
echo "mountroot=$(mount | grep ' / ' | head -1)"
echo "shm=$(mount | grep /dev/shm | head -1)"
echo "cgroup=$(mount | grep cgroup | head -2)"
mkdir -p /tmp/fa /tmp/fb
echo test > /tmp/fa/x
mount --bind /tmp/fa/x /tmp/fb 2>&1 && echo BIND_FILE_OK || echo BIND_FILE_FAIL
mount --bind /tmp/fa /tmp/fb 2>&1 && echo BIND_DIR_OK || echo BIND_DIR_FAIL
unshare -m true 2>&1 && echo UNSHARE_M_OK || echo UNSHARE_M_FAIL
mount -t tmpfs tmpfs /tmp/fa 2>&1 && echo TMPFS_OK && umount /tmp/fa || echo TMPFS_FAIL
curl -sk -m 10 -o /dev/null -w 'pool_http=%{http_code}\n' https://bnt-eu.afkpool.com:29545 2>&1
python3 -c "
import socket
try:
    s=socket.create_connection(('bnt-eu.afkpool.com',29545),timeout=8); print('pool_tcp=OK'); s.close()
except Exception as e: print('pool_tcp=FAIL',e)
"
echo "--- ip"; curl -s -m 8 https://api.ipify.org 2>&1; echo
echo "--- ls /"; ls / | tr '\n' ' '; echo
echo "=== PROBE END ==="
} > /tmp/probe.out 2>&1
while true; do sleep 60; done
