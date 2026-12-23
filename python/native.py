"""Optional in-process profile interface. Supply a trusted local library path."""

from ctypes import CDLL, POINTER, c_int, c_int64, c_uint64


def checked(value, low, high):
    if type(value) is not int or not low <= value <= high:
        raise ValueError("integer input out of range")
    return value


class Solver:
    def __init__(self, library):
        self.fn = CDLL(str(library)).kemeny_profile
        self.fn.restype = c_int
        self.fn.argtypes = [
            c_int,
            c_int,
            POINTER(c_int),
            POINTER(c_int64),
            c_int,
            c_int,
            c_uint64,
            POINTER(c_int),
            POINTER(c_int64),
        ]

    def aggregate(self, ballots, weights=None, *, strict=False, limit=16, budget=0):
        rows = [list(row) for row in ballots]
        n = checked(len(rows[0]) if rows else 0, 0, 2000)
        m = checked(len(rows), 0, 2**31 - 1)
        weights = [1] * m if weights is None else list(weights)
        if len(weights) != m or any(len(row) != n for row in rows):
            raise ValueError("invalid shape")
        x = (c_int * (m * n))(
            *(
                -1 if v is None else checked(v, -1, 2**31 - 1)
                for row in rows
                for v in row
            )
        )
        w = (c_int64 * m)(*(checked(v, 0, 2**59 - 1) for v in weights))
        ranks = (c_int * n)()
        bounds = (c_int64 * 2)()
        if self.fn(
            n,
            m,
            x,
            w,
            bool(strict),
            checked(limit, 0, 24),
            checked(budget, 0, 2**64 - 1),
            ranks,
            bounds,
        ):
            raise ValueError("native solver failed, check weights and total cost")
        return dict(
            lower=bounds[0],
            upper=bounds[1],
            exact=bounds[0] == bounds[1],
            ranks=list(ranks),
        )
