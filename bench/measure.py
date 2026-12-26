import fcntl, os, pty, re, struct, subprocess, sys, tempfile, termios, time

LIMIT = 20
TMUX = ["tmux", "-L", "bigjson-bench", "-f", "/dev/null"]


def tmux(*args):
    return subprocess.run(TMUX + list(args), capture_output=True, text=True).stdout


def first_screen(argv, text):
    start = time.perf_counter()
    pid, fd = pty.fork()
    if pid == 0:
        fcntl.ioctl(0, termios.TIOCSWINSZ, struct.pack("HHHH", 24, 110, 0, 0))
        os.environ["TERM"] = "xterm-256color"
        os.execv(argv[0], argv)
    seen = b""
    while text.encode() not in seen:
        seen += os.read(fd, 65536)
    took = time.perf_counter() - start
    os.write(fd, b"q")
    try:
        while os.read(fd, 65536):
            pass
    except OSError:
        pass
    os.waitpid(pid, 0)
    return took


def wait(text, start):
    while time.perf_counter() - start < LIMIT:
        screen = tmux("capture-pane", "-p")
        if text in screen:
            return time.perf_counter() - start
    tmux("kill-server")
    sys.exit(f"no {text!r} within {LIMIT} s, the screen is:\n{screen}")


def press(keys, text):
    start = time.perf_counter()
    tmux("send-keys", *keys)
    return wait(text, start)


def launch(argv, log):
    start = time.perf_counter()
    tmux("new-session", "-d", "-x", "110", "-y", "24", "/usr/bin/time", "-l", "-o", log, *argv)
    return start


def leave():
    start = time.perf_counter()
    tmux("send-keys", "q")
    while subprocess.run(TMUX + ["has-session"], capture_output=True).returncode == 0:
        pass
    return time.perf_counter() - start


def measure(argv, first, last, needle, hit):
    log = os.path.join(tempfile.gettempdir(), "bigjson-bench.log")
    opened = first_screen(argv, first)
    start = launch(argv, log)
    wait(first, start)
    tmux("send-keys", "G")
    cold_end = wait(last, start)
    leave()

    wait(first, launch(argv, log))
    time.sleep(2)
    end = press(["G"], last)
    press(["g"], first)
    tmux("send-keys", "/")
    time.sleep(0.2)
    tmux("send-keys", "-l", needle)
    time.sleep(0.2)
    found = press(["Enter"], hit)
    gone = leave()
    with open(log) as usage:
        memory = int(re.search(r"(\d+)\s+peak memory", usage.read())[1]) / 1e6
    os.unlink(log)
    return opened, cold_end, end, found, gone, memory


path, first, last, needle, hit, runs = *sys.argv[1:6], int(sys.argv[6])
programs = sys.argv[7:]
for program in programs:
    first_screen([program, path], first)
print(f"{'program':9}{'first screen':>14}{'open, go to end':>17}{'end later':>11}{'search':>9}{'quit':>9}{'own memory':>13}")
for _ in range(runs):
    for program in programs:
        opened, cold, end, found, gone, memory = measure([program, path], first, last, needle, hit)
        print(f"{os.path.basename(program):9}{opened:12.3f} s{cold:15.2f} s{end:9.2f} s{found:7.2f} s{gone:7.2f} s{memory:10.1f} MB", flush=True)
