import os, subprocess, http.server, json, socket, time

OUT = "/tmp/probe.out"

def sh(c, t=20):
    try:
        r = subprocess.run(c, shell=True, capture_output=True, text=True, timeout=t)
        return (r.stdout or "") + (r.stderr or "")
    except Exception as e:
        return "ERR:%s" % e

def probe():
    o = []
    o.append("=== PROBE START %s ===" % time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()))
    o.append("nproc=%s" % sh("nproc").strip())
    o.append("cpu.max=%s" % sh("cat /sys/fs/cgroup/cpu.max").strip())
    o.append("mem.max=%s" % sh("cat /sys/fs/cgroup/memory.max").strip())
    o.append("uid=%s user=%s" % (sh("id -u").strip(), sh("id -un").strip()))
    o.append("avx512=%s avx2=%s" % (sh("grep -c avx512 /proc/cpuinfo").strip(), sh("grep -c avx2 /proc/cpuinfo").strip()))
    o.append("CapEff=%s" % sh("grep CapEff /proc/self/status").strip())
    o.append("Seccomp=%s" % sh("grep Seccomp /proc/self/status").strip())
    o.append("cpuinfo_model=%s" % sh("grep -m1 'model name' /proc/cpuinfo").strip())
    o.append("mountroot=%s" % sh("mount | grep ' / ' | head -1").strip())
    o.append("shm=%s" % sh("mount | grep /dev/shm | head -1").strip())
    o.append("cgroup=%s" % sh("mount | grep cgroup | head -2").strip().replace("\n", " | "))
    o.append("lsdevshm=%s" % sh("ls -la /dev/shm | head -5").strip().replace("\n", " | "))
    o.append("--- mount --bind")
    o.append(sh("mkdir -p /tmp/fa /tmp/fb; echo test > /tmp/fa/x; mount --bind /tmp/fa/x /tmp/fb && echo BIND_FILE_OK || echo BIND_FILE_FAIL"))
    o.append(sh("mount --bind /tmp/fa /tmp/fb >/dev/null 2>&1 && echo BIND_DIR_OK || echo BIND_DIR_FAIL"))
    o.append("--- unshare")
    o.append(sh("unshare -m true >/dev/null 2>&1 && echo UNSHARE_M_OK || echo UNSHARE_M_FAIL"))
    o.append("--- tmpfs")
    o.append(sh("mount -t tmpfs tmpfs /tmp/fa >/dev/null 2>&1 && echo TMPFS_OK && umount /tmp/fa || echo TMPFS_FAIL"))
    o.append("--- caps")
    o.append(sh("grep -E 'Cap(Inh|Prm|Eff|Bnd|Amb)' /proc/self/status"))
    o.append("--- egress")
    o.append("pool_curl=%s" % sh("curl -sk -m 10 -o /dev/null -w '%{http_code}' https://bnt-eu.afkpool.com:29545").strip())
    try:
        s = socket.create_connection(("bnt-eu.afkpool.com", 29545), timeout=8); o.append("pool_tcp=OK"); s.close()
    except Exception as e:
        o.append("pool_tcp=FAIL %s" % e)
    o.append("ip=%s" % sh("curl -s -m 8 https://api.ipify.org").strip())
    o.append("lsroot=%s" % sh("ls / | tr '\\n' ' '").strip())
    o.append("os_release=%s" % sh("cat /etc/os-release | head -3").strip().replace("\n", " | "))
    o.append("kernel=%s" % sh("uname -a").strip())
    o.append("=== PROBE END ===")
    txt = "\n".join(o) + "\n"
    try:
        open(OUT, "w").write(txt)
    except Exception as e:
        return "cannot write: %s" % e
    return txt

class H(http.server.BaseHTTPRequestHandler):
    def do_GET(self):
        if self.path.startswith("/probe"):
            try:
                body = open(OUT, "rb").read()
            except Exception as e:
                body = b"no probe file: " + str(e).encode()
        elif self.path.startswith("/reprobe"):
            body = probe().encode()
        else:
            body = b"ok"
        self.send_response(200)
        self.send_header("Content-Type", "text/plain")
        self.end_headers()
        self.wfile.write(body)
    def log_message(self, *a):
        pass

def main():
    try:
        probe()
    except Exception:
        pass
    port = int(os.environ.get("PORT", "8080"))
    http.server.HTTPServer(("0.0.0.0", port), H).serve_forever()


if __name__ == "__main__":
    main()
