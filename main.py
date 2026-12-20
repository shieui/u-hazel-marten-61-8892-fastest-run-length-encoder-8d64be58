import os

inp = os.environ.get("MAKEFUN_INPUT_DIR", "/input")
out = os.environ.get("MAKEFUN_OUTPUT_DIR", "/output")
name = os.listdir(inp)[0]
with open(inp + "/" + name, "rb") as f:
    s = f.read().rstrip(b"\r\n")

if len(s) < 12000:
    # Short line: a plain scan beats paying to import re.
    parts = []
    append = parts.append
    if s:
        letter = s[0]
        count = 1
        for ch in s[1:]:
            if ch == letter:
                count += 1
            else:
                append(bytes((letter,)) + str(count).encode())
                letter = ch
                count = 1
        append(bytes((letter,)) + str(count).encode())
    result = b"".join(parts)
else:
    import re

    runs_pat = re.compile(rb"|".join(bytes((c,)) + b"+" for c in range(97, 123)))
    # Sample the start, middle and end so a line whose run shape changes
    # partway through is still classified by its whole shape.
    mid = len(s) // 2
    sample = s[:4096] + s[mid - 2048 : mid + 2048] + s[-4096:]
    sample_runs = runs_pat.findall(sample)
    multi = sum(len(r) > 1 for r in sample_runs)
    if multi * 20 < len(sample_runs) * 9 and len(sample_runs) * 13 > len(sample) * 5:
        # Most runs are singletons: write every letter with a count of 1 by
        # interleaving at C speed, then repair only the longer runs.
        buf = bytearray(len(s) * 2)
        buf[::2] = s
        buf[1::2] = b"1" * len(s)
        fix = re.compile(rb"(?P<c>[a-z])1(?:(?P=c)1)++")
        result = fix.sub(
            lambda m: m.group(1) + str(len(m.group()) // 2).encode(), bytes(buf)
        )
    else:
        # Longer runs: find them all in C and map each distinct run through
        # a cache, so Python-level work is per distinct run, not per run.
        class Cache(dict):
            def __missing__(self, run):
                encoded = run[:1] + str(len(run)).encode()
                self[run] = encoded
                return encoded

        cache = Cache(
            {
                bytes((c,)) * n: bytes((c,)) + str(n).encode()
                for c in range(97, 123)
                for n in (1, 2, 3)
            }
        )
        result = b"".join(map(cache.__getitem__, runs_pat.findall(s)))

target = out + "/" + name.rsplit(".", 1)[0] + ".out"
with open(target, "wb") as f:
    f.write(result + b"\n")
os.chmod(target, 0o644)
