"""Terrain shapes in world units, turned into painted tiles.

The Grid's cells are half a world unit, so every shape edge sits on a
multiple of 0.5. Solid shapes merge into one set of cells and each cell gets
the 9-slice piece its neighbours call for: grass on top, rock down the sides,
a rounded bottom. Thin platforms and water are painted as they are.
"""
import assets

CELL = 0.5


def cell(v):
    c = v / CELL
    assert abs(c - round(c)) < 1e-6, "%s is not on the 0.5 grid" % v
    return int(round(c))


class Terrain:
    def __init__(self, style="green"):
        self.style = style
        self.solid = set()
        self.thin = {}       # cell -> piece name (no style prefix)
        self.wet = {}        # cell -> water piece name

    def block(self, x0, y0, x1, y1):
        """A solid area from (x0, y0) to (x1, y1), world units."""
        for cx in range(cell(x0), cell(x1)):
            for cy in range(cell(y0), cell(y1)):
                self.solid.add((cx, cy))
        return self

    def platform(self, x0, x1, top):
        """A thin floating platform one unit thick whose top is at `top`."""
        a, b, row = cell(x0), cell(x1), cell(top) - 1
        assert b - a >= 2
        for cx in range(a, b):
            part = "left" if cx == a else "right" if cx == b - 1 else ""
            self.thin[(cx, row)] = "thin_top" + ("_" + part if part else "")
            self.thin[(cx, row - 1)] = "thin_bottom" + ("_" + part if part else "")
        return self

    def water(self, x0, x1, top, bottom):
        """Water from `top` down to `bottom`, painted (no collider)."""
        for cx in range(cell(x0), cell(x1)):
            for cy in range(cell(bottom), cell(top)):
                depth = cell(top) - 1 - cy
                self.wet[(cx, cy)] = "water_top" if depth == 0 else "water_mid" if depth == 1 else "water"
        return self

    def _variant(self, piece, cx, cy):
        """A tile for the piece, varied by position so long runs do not repeat exactly."""
        options = [k for k in assets.TILES if k == piece or k.startswith(piece + "_") and k[len(piece) + 1:].isdigit()]
        options.sort()
        return assets.TILES[options[(cx * 7 + cy * 3) % len(options)]]

    def _piece(self, cx, cy):
        s = self.solid
        up, down = (cx, cy + 1) in s, (cx, cy - 1) in s
        left, right = (cx - 1, cy) in s, (cx + 1, cy) in s
        if not up:
            row = "top"
        elif not down:
            row = "bottom"
        else:
            row = ""
        side = "left" if not left else "right" if not right else ""
        if row and side:
            return "%s_%s" % (row, side)
        return row or side or "fill"

    def solid_cells(self):
        cells = {}
        for (cx, cy) in self.solid:
            piece = "%s_%s" % (self.style, self._piece(cx, cy))
            cells[(cx, cy)] = self._variant(piece, cx, cy)
        for (cx, cy), piece in self.thin.items():
            cells[(cx, cy)] = self._variant("%s_%s" % (self.style, piece), cx, cy)
        return cells

    def water_cells(self):
        return {c: self._variant(p, *c) for c, p in self.wet.items()}

    def top_at(self, x):
        """Highest solid top at world x, or None."""
        cx = int(x // CELL)
        tops = [(cy + 1) * CELL for (c, cy) in list(self.solid) + list(self.thin) if c == cx]
        return max(tops) if tops else None
