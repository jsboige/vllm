"""Python side of the exponent-width measure (run with -I)."""
import sys

cases = [(1.7e-9, 1), (3.2e-15, 1), (4e-15, 0), (1e-14, 0), (1.234e100, 2), (190569292.0, 0)]
print(sys.version.split()[0])
for x, d in cases:
    print(f"{x!r} E{d} -> " + "{:.{d}e}".format(x, d=d) + "   g -> " + "{:g}".format(x)
          + "   repr -> " + repr(x))
