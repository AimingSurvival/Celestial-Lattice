"""Check the simulator's default run against high-precision arithmetic.

The path of a ball through a lattice of spheres is chaotic: every bounce
magnifies small errors. This script repeats the default 3D run with hundreds
of digits and measures how far the browser's double-precision path drifts.

    pip install mpmath
    python high_precision.py            # prints the comparison
    python high_precision.py --plot     # also redraws ../docs/precision.png
"""
import csv
import os
import sys

from mpmath import cos, mp, mpf, pi, sin, sqrt

HERE = os.path.dirname(os.path.abspath(__file__))


def simulate(digits, collisions=100, a="4", obstacle="1.55", projectile="0.40",
             theta_deg="31"):
    """Collision points of the injected ball, with `digits` decimal digits."""
    mp.dps = digits
    a, R = mpf(a), mpf(obstacle) + mpf(projectile)
    offset, theta = mpf("0.48") * a, mpf(theta_deg) * pi / 180
    p, d = [mpf(0)] * 3, [cos(theta), sin(theta), mpf(0)]
    points, last = [], None
    step = float(a) / 2
    for _ in range(collisions):
        # Walk along the ray in half-cell steps and test the 27 nearby spheres.
        fp, fd = [float(v) for v in p], [float(v) for v in d]
        best, tested, s = None, set(), 0.0
        while best is None or s < float(best[0]) + float(a):
            cell = [round((fp[i] + fd[i] * s - float(offset)) / float(a)) for i in range(3)]
            for dx in (-1, 0, 1):
                for dy in (-1, 0, 1):
                    for dz in (-1, 0, 1):
                        key = (cell[0] + dx, cell[1] + dy, cell[2] + dz)
                        if key in tested or key == last:
                            continue
                        tested.add(key)
                        centre = [offset + a * k for k in key]
                        oc = [p[i] - centre[i] for i in range(3)]
                        b = sum(oc[i] * d[i] for i in range(3))
                        disc = b * b - sum(v * v for v in oc) + R * R
                        if disc <= 0:
                            continue
                        t = -b - sqrt(disc)
                        if t > 0 and (best is None or t < best[0]):
                            best = (t, key, centre)
            s += step
            if s > 2000:  # only seen in low-precision runs that have gone astray
                return points
        t, last, centre = best
        p = [p[i] + d[i] * t for i in range(3)]
        n = [(p[i] - centre[i]) / R for i in range(3)]
        dn = sum(d[i] * n[i] for i in range(3))
        d = [d[i] - 2 * dn * n[i] for i in range(3)]
        points.append(p)
    return points


def distance(p, q):
    return float(sqrt(sum((mpf(p[i]) - q[i]) ** 2 for i in range(3))))


def main():
    reference = simulate(300)
    check = simulate(200)
    print(f"300 and 200 digits agree at collision 100 to {distance(check[-1], reference[-1]):.0e}")
    with open(os.path.join(HERE, "app_default_run.csv"), newline="") as f:
        next(f)
        app = [[row["x"], row["y"], row["z"]] for row in csv.DictReader(f)]
    error = [distance(p, q) for p, q in zip(app, reference)]
    print("\ncollision   error of the browser run")
    for n in (1, 3, 5, 8, 10, 12, 15, 20, 50, 100):
        print(f"{n:9d}   {error[n - 1]:.1e}")
    print("\nposition at collision 100")
    print("  browser  ", ", ".join(f"{float(v):9.4f}" for v in app[-1]))
    print("  reference", ", ".join(f"{float(v):9.4f}" for v in reference[-1]))
    for digits in (16, 30, 50, 80, 100):
        run = simulate(digits)
        bad = next((n + 1 for n in range(100)
                    if n >= len(run) or distance(run[n], reference[n]) > 1e-6), None)
        print(f"{digits:4d} digits: " + (f"off by more than 1e-6 from collision {bad}" if bad
                                         else "correct to 1e-6 for all 100 collisions"))
    if "--plot" in sys.argv:
        plot(error)


def plot(error):
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    fig, ax = plt.subplots(figsize=(8, 4.4), dpi=160)
    n = range(1, 31)
    ax.semilogy(n, error[:30], color="#257de0", lw=2, marker="o", ms=5, mec="white", mew=1)
    ax.axhline(4, color="#9c9c9c", lw=1)
    ax.text(0.3, 6, "one lattice spacing (4)", ha="left", va="bottom", color="#666666", fontsize=10)
    ax.set_title("After about 11 collisions, rounding error swamps the answer", loc="left",
                 fontsize=13, color="#191919", pad=12)
    ax.set_xlabel("Collision number", color="#666666")
    ax.set_ylabel("Distance from the true position", color="#666666")
    ax.set_ylim(1e-14, 1e3)
    ax.set_xlim(0, 30.5)
    ax.grid(axis="y", color="#ececec", lw=0.8)
    ax.tick_params(colors="#666666", length=0)
    for side in ("top", "right", "left"):
        ax.spines[side].set_visible(False)
    ax.spines["bottom"].set_color("#cccccc")
    fig.tight_layout()
    fig.savefig(os.path.join(HERE, "..", "docs", "precision.png"))


if __name__ == "__main__":
    main()
