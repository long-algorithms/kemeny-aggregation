"""Fixed synthetic seeds and three unmodified PrefLib inputs."""

import hashlib
import random
import re
from pathlib import Path
from urllib.request import urlopen

DATA = {
    "apa-ignore": (
        "00028%20-%20apa/00028-00000003.soi",
        "85d7ddc613326e4fc82e32c25c1f0aaf06ccfb4f9e5d0a10b5ae9879e2cb2f3d",
    ),
    "apa-bottom": (
        "00028%20-%20apa/00028-00000003.toc",
        "bac0a3d3787772f7f039a34ce1029db74f5aa560e1e45dc1320bbb81793cedd6",
    ),
    "dublin-west": (
        "00001%20-%20irish/00001-00000002.soi",
        "44732e5d9029ab7230284cb07fd83bef6e097e85a34e32ad487b4413a2641462",
    ),
}


def preflib(name):
    path, digest = DATA[name]
    file = Path("build/data") / path.split("/")[-1]
    if not file.exists():
        file.parent.mkdir(parents=True, exist_ok=True)
        data = urlopen(
            "https://raw.githubusercontent.com/PrefLib/PrefLib-Data/main/datasets/"
            + path,
            timeout=30,
        ).read()
        if hashlib.sha256(data).hexdigest() != digest:
            raise ValueError("source changed")
        file.write_bytes(data)
    data = file.read_bytes()
    if hashlib.sha256(data).hexdigest() != digest:
        raise ValueError("profile hash mismatch")
    text = data.decode()
    n = int(re.search("# NUMBER ALTERNATIVES: (.*)", text)[1])
    rows = []
    for line in text.splitlines():
        if not line or line.startswith("#"):
            continue
        w, order = line.split(":")
        r = [-1] * n
        for pos, group in enumerate(re.findall(r"\{[^}]+\}|\d+", order)):
            for x in group.strip("{}").split(","):
                i = int(x) - 1
                assert 0 <= i < n and r[i] == -1
                r[i] = pos
        rows.append((int(w), r))
    assert sum(w for w, _ in rows) == int(re.search("# NUMBER VOTERS: (.*)", text)[1])
    return rows


def synthetic(n, seed, levels=None):
    rng = random.Random(seed)
    return [
        (
            1,
            [
                -1 if rng.random() < 0.1 else rng.randrange(levels or n // 2)
                for _ in range(n)
            ],
        )
        for _ in range(25)
    ]


def press():
    # Press's ten small-example preference lists, indexed alphabetically.
    out = []
    for xs in [
        [0, 3, 6],
        [0, 5, 10, 3],
        [4, 11, 12],
        [4, 1, 11, 10],
        [0, 3],
        [8, 12, 9],
        [5, 1, 12, 6, 9],
        [2, 9],
        [2, 7],
        [4, 7],
    ]:
        out.append((1, [xs.index(i) if i in xs else -1 for i in range(13)]))
    return out


def profiles():
    for n in (10, 12, 14, 16):
        for seed in range(3):
            yield f"random-{n}-{seed}", synthetic(n, seed)
    for n in (12, 14, 16):
        yield f"dense-{n}", synthetic(n, 3, 3)
    for name in DATA:
        yield name, preflib(name)
    yield "press", press()


def serialize(rows):
    return f"{len(rows[0][1])} {len(rows)}\n" + "".join(
        " ".join(map(str, [w] + r)) + "\n" for w, r in rows
    )
