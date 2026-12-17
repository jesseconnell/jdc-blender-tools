"""Propeller profile and mesh generation, independent of Blender."""
import math
from abc import ABC, abstractmethod
from dataclasses import dataclass

if __package__:
    from .shaft_profile import SHAFT_PROFILE, AXLE_PROFILE, HANDLE_PROFILE, PUSHER_PROFILE
else:
    from shaft_profile import SHAFT_PROFILE, AXLE_PROFILE, HANDLE_PROFILE, PUSHER_PROFILE

class Angle(ABC):
    """An angle stored in radians, with a concrete display unit."""

    @classmethod
    @abstractmethod
    def _from_radians(cls, radians: float):
        """Construct this angle type from radians."""

    @abstractmethod
    def _value(self):
        """Return the value in this angle's display unit."""

    def copy(self):
        return self._make_angle(self.radians)

    def _make_angle(self, radians: float):
        return type(self)._from_radians(radians)

    @property
    def degrees(self):
        return math.degrees(self.radians)

    def to_degrees(self):
        return Degrees(self.degrees)

    def to_radians(self):
        return Radians(self.radians)

    def cos(self): return math.cos(self.radians)
    def sin(self): return math.sin(self.radians)

    def __repr__(self):
        return f"{type(self).__name__}({self._value()!r})"

    def __add__(self, rhs: 'Angle'):
        return self._make_angle(self.radians + rhs.radians)
    def __sub__(self, rhs: 'Angle'):
        return self._make_angle(self.radians - rhs.radians)
    def __iadd__(self, rhs: 'Angle'):
        self.radians += rhs.radians
        return self
    def __isub__(self, rhs: 'Angle'):
        self.radians -= rhs.radians
        return self
    def __mul__(self, rhs: float):
        return self._make_angle(self.radians * rhs)
    def __imul__(self, rhs: float):
        self.radians *= rhs
        return self
    def __truediv__(self, rhs):
        if isinstance(rhs, Angle):
            return self.radians/rhs.radians
        return self._make_angle(self.radians/rhs)


class Radians(Angle):
    def __init__(self, radians: float = 0):
        self.radians = radians

    @classmethod
    def _from_radians(cls, radians: float):
        return cls(radians)

    def _value(self):
        return self.radians

    def __str__(self):
        return f"{self.radians} rad"


class Degrees(Angle):
    def __init__(self, degrees: float = 0):
        self.radians = math.radians(degrees)

    @classmethod
    def _from_radians(cls, radians: float):
        return cls(math.degrees(radians))

    def _value(self):
        return self.degrees

    def __str__(self):
        return f"{self.degrees}°"


class Point:
    def __init__(self, x: float = None, y: float = None, angle: Angle = None, dist: float = None):
        byxy = x is not None and y is not None
        byad = angle is not None and dist is not None
        if byad:
            if byxy:
                raise Exception(f"Point constructed with bad arguments {x}, {y}, {angle}, {dist}")
            self.x = dist * angle.cos()
            self.y = dist * angle.sin()
        else:
            self.x = x if x else 0
            self.y = y if y else 0

    def clone(self):
        return Point(self.x, self.y)

    def __add__(self, rhs: 'Point'):
        return Point(self.x + rhs.x, self.y + rhs.y)

    def __sub__(self, rhs: 'Point'):
        return Point(self.x - rhs.x, self.y - rhs.y)

    def __mul__(self, z: float):
        return Point(self.x*z, self.y*z)

    def __truediv__(self, z: float):
        return self.__mul__(1.0/z)

    def __neg__(self):
        return self.__mul__(-1.0)

    def project(self, angle: Angle, dist: float):
        return Point(self.x + dist*angle.cos(), self.y + dist*angle.sin())

    def angle(self) -> Angle:
        return Radians(math.atan2(self.y, self.x))

    def dist(self):
        return math.sqrt(self.x*self.x + self.y*self.y)

    def point(self):
        return (self.x, self.y)

    def mirrorx(self):
        return Point(-self.x, self.y)

    def mirrory(self):
        return Point(self.x, -self.y)

    def rotate(self, angle: Angle) -> 'Point':
        x = angle.cos()*self.x - angle.sin( )*self.y
        y = angle.sin()*self.x + angle.cos()*self.y
        return Point(x, y)

    def __iadd__(self, rhs: 'Point'):
        self.x += rhs.x
        self.y += rhs.y
        return self

    def __isub__(self, rhs: 'Point'):
        self.x -= rhs.x
        self.y -= rhs.y
        return self

    def __imul__(self, z: float):
        self.x *= z
        self.y *= z

    def __idiv__(self, z: float):
        return self.__imul__(1.0/z)

    def __str__(self):
        return f"({self.x}, {self.y})"

    def __repr__(self):
        return f"Point{self}"

    def __eq__(self, rhs):
        return self.point() == rhs.point()


class ChordFillet:
    def __init__(self, base_radius, fillet_radius: float, spoke_width: float, on_ring: bool):
        self.base_radius = base_radius
        self.fillet_radius = fillet_radius
        self.spoke_width = spoke_width
        self.on_ring = on_ring

    def angle_to_center(self) -> Angle:
        h = self.spoke_width * 0.5 / self.base_radius
        r = self.fillet_radius / self.base_radius
        df = 1.0 - r if self.on_ring else 1.0 + r
        a = Radians(math.asin((h + r)/df))
        return a

    def center(self) -> Point:
        d = self.base_radius
        rdir = -1.0 if self.on_ring else 1.0
        d += rdir*self.fillet_radius
        a = self.angle_to_center()
        c = Point(angle=a, dist=d)
        return c

    def points(self, num):
        c = self.center()
        a1 = self.angle_to_center()
        if self.on_ring:
            a2 = Degrees(-90)
        else:
            a1 += Degrees(180)
            a2 = Degrees(270)


        astep = (a2 - a1)/num

        return [c.project(a1 + astep*i, self.fillet_radius)for i in range(num + 1)]


class SpokedWheel:
    def __init__(self,
                 inside_radius: float,
                 outside_radius: float,
                 inside_fillet_radius: float,
                 outside_fillet_radius: float,
                 ring_width: float,
                 blade_width: float,
                 num_blades: int,
                 outside_points: int,
                 inside_points: int,
                 fillet_points: int,
                 spoke_segments: int = 1,
                 twist: Angle = None,
                 twist_start_radius: float = None,
                 twist_spokes_only: bool = False):
        if not isinstance(spoke_segments, int) or isinstance(spoke_segments, bool) or spoke_segments < 1:
            raise ValueError("spoke_segments must be a positive integer")
        self.inside_radius = inside_radius
        self.outside_radius = outside_radius
        self.inside_fillet_radius = inside_fillet_radius
        self.outside_fillet_radius = outside_fillet_radius
        self.ring_width = ring_width
        self.blade_width = blade_width
        self.num_blades = num_blades
        self.outside_points = outside_points
        self.inside_points = inside_points
        self.fillet_points = fillet_points
        self.spoke_segments = spoke_segments
        self.twist = twist if twist is not None else Degrees(0)
        self.twist_start_radius = inside_radius if twist_start_radius is None else twist_start_radius
        self.twist_spokes_only = twist_spokes_only
        if ring_width <= 0 or outside_radius - ring_width <= inside_radius:
            raise ValueError("ring_width must be positive and leave room for the spokes")
        if not isinstance(self.twist, Angle):
            raise TypeError("twist must be an Angle, such as Degrees(30)")
        if not 0 <= self.twist_start_radius < outside_radius - ring_width:
            raise ValueError("twist_start_radius must be nonnegative and less than the ring's inner radius")

    def blade_angle(self):
        return Degrees(360)/self.num_blades

    def hole_points(self):
        inside_radius = self.inside_radius
        outside_radius = self.outside_radius - self.ring_width
        inside_fillet_radius = self.inside_fillet_radius
        outside_fillet_radius = self.outside_fillet_radius
        blade_width = self.blade_width

        # generate four sets of fillet points,
        # all points rotating counter-clockwise

        #       c   \
        #     /   \  \
        #    d      \  \
        #   |        \  \
        #    a_______ b  |
        #     _______    |
        #    /       \   |
        #   |        /  /
        #    \      /  /

        fclose = ChordFillet(base_radius=inside_radius, fillet_radius=inside_fillet_radius,
                             spoke_width=blade_width, on_ring=False)
        ffar = ChordFillet(base_radius=outside_radius, fillet_radius=outside_fillet_radius,
                           spoke_width=blade_width, on_ring=True)

        apoints = fclose.points(self.fillet_points)
        bpoints = list(reversed(ffar.points(self.fillet_points)))
        cpoints = list(reversed([p.mirrory().rotate(self.blade_angle()) for p in bpoints]))
        dpoints = list(reversed([p.mirrory().rotate(self.blade_angle()) for p in apoints]))

        # Each pair of fillets must fit within the angle between blades.
        pitch = self.blade_angle().radians
        if 2 * apoints[0].angle().radians > pitch:
            raise ValueError("Inside fillets overlap between blades")
        if 2 * bpoints[-1].angle().radians > pitch:
            raise ValueError("Outside fillets overlap between blades")

        def arc_between(start, end, radius, steps, counterclockwise):
            start_angle = start.angle().radians
            end_angle = end.angle().radians
            if counterclockwise:
                sweep = (end_angle - start_angle) % (2 * math.pi)
            else:
                sweep = -((start_angle - end_angle) % (2 * math.pi))
            return [Point(angle=Radians(start_angle + sweep * i / steps), dist=radius)
                    for i in range(1, steps)]

        outside_steps = max(1, math.ceil(self.outside_points / self.num_blades))
        inside_steps = max(1, math.ceil(self.inside_points / self.num_blades))
        outside_arc = arc_between(start=bpoints[-1], end=cpoints[0], radius=outside_radius,
                                  steps=outside_steps, counterclockwise=True)
        inside_arc = arc_between(start=dpoints[-1], end=apoints[0], radius=inside_radius,
                                 steps=inside_steps, counterclockwise=False)

        def spoke_between(start, end):
            # Fillets already include the endpoints; add only interior vertices.
            return [start + (end - start) * (i / self.spoke_segments)
                    for i in range(1, self.spoke_segments)]

        points = (apoints + spoke_between(apoints[-1], bpoints[0]) + bpoints
                  + outside_arc + cpoints + spoke_between(cpoints[-1], dpoints[0])
                  + dpoints + inside_arc)

        if self.twist.radians == 0:
            return points

        if self.twist_spokes_only:
            # The two spoke sides have the same endpoint radii by symmetry.
            start_radius = apoints[-1].dist()
            end_radius = bpoints[0].dist()
            if end_radius <= start_radius:
                raise ValueError("Spoke fillets leave no radial distance for the twist")
        else:
            start_radius = self.twist_start_radius
            end_radius = outside_radius

        def twist_point(point):
            fraction = (point.dist() - start_radius) / (end_radius - start_radius)
            fraction = max(0.0, min(1.0, fraction))
            return point.rotate(self.twist * fraction)

        return [twist_point(point) for point in points]

    def outer_ring_points(self, hole_points):
        """Project each hole's outer arc onto the wheel's outer radius."""
        # Include the two circle/fillet junctions but none of the other
        # fillet points. Fill the gaps between consecutive arcs separately.
        first = 2 * self.fillet_points + self.spoke_segments
        steps = max(1, math.ceil(self.outside_points / self.num_blades))
        arc = hole_points[first:first + steps + 1]
        scale = self.outside_radius / (self.outside_radius - self.ring_width)
        if self.outside_points <= 0:
            raise ValueError("outside_points must be positive")
        pitch = self.blade_angle()
        arcs = [[(point * scale).rotate(pitch * i) for point in arc]
                for i in range(self.num_blades)]
        max_step = 2 * math.pi / self.outside_points
        points = []
        for i, current in enumerate(arcs):
            points.extend(current)
            start = current[-1].angle().radians
            end = arcs[(i + 1) % len(arcs)][0].angle().radians
            sweep = (end - start) % (2 * math.pi)
            segments = max(1, math.ceil(sweep / max_step))
            points.extend(Point(angle=Radians(start + sweep * j / segments),
                                dist=self.outside_radius)
                          for j in range(1, segments))
        return points




def generate_profile(**kwargs):
    """Return an outer boundary and opening boundaries as 2D point lists."""
    wheel = SpokedWheel(**kwargs)
    opening = wheel.hole_points()
    holes = [[p.rotate(wheel.blade_angle() * i) for p in opening]
             for i in range(wheel.num_blades)]
    return wheel.outer_ring_points(opening), holes


def extrude_profile(outer, holes, height, vertical_steps, rotation, triangulate, bore=None, bore_pitch=50.0,
                    skip_tessellation=frozenset(), boundary_groups=None):
    """Extrude oriented loops; triangulate receives loops and returns index triples."""
    if not math.isfinite(height) or height <= 0:
        raise ValueError("Height must be finite and positive")
    if not isinstance(vertical_steps, int) or vertical_steps < 1:
        raise ValueError("Vertical steps must be a positive integer")
    if not math.isfinite(rotation) or abs(rotation / vertical_steps) >= math.pi:
        raise ValueError("Rotation per vertical step must be less than 180 degrees")

    def orient(loop, ccw):
        xy = [p.point() for p in loop]
        # Straight runs need no intermediate vertices; Blender's tessellator
        # can otherwise emit zero-area triangles along collinear boundaries.
        changed = True
        while changed and len(xy) > 3:
            changed = False
            kept = []
            for i, b in enumerate(xy):
                a, c = xy[i-1], xy[(i+1) % len(xy)]
                cross = (b[0]-a[0])*(c[1]-b[1]) - (b[1]-a[1])*(c[0]-b[0])
                scale = max(1.0, math.dist(a, b) * math.dist(b, c))
                if abs(cross) < 1e-10 * scale and (b[0]-a[0])*(c[0]-b[0]) + (b[1]-a[1])*(c[1]-b[1]) >= 0:
                    changed = True
                else:
                    kept.append(b)
            if len(kept) < 3:
                break
            xy = kept
        area = sum(a[0] * b[1] - b[0] * a[1]
                   for a, b in zip(xy, xy[1:] + xy[:1]))
        if len(xy) < 3 or area == 0:
            raise ValueError("Each boundary must enclose an area")
        return xy if (area > 0) == ccw else list(reversed(xy))

    loops = [orient(outer, True)] + [orient(hole, False) for hole in holes]
    if bore:
        if not math.isfinite(bore_pitch) or bore_pitch <= 0:
            raise ValueError("Shaft pitch must be positive")
        bore_loop = orient(bore, False)
        bore_radius = max(math.hypot(x, y) for x, y in bore_loop)
        # Keep the entire rotating bore inside the closest blade opening.
        def distance_to_segment(a, b):
            dx, dy = b[0]-a[0], b[1]-a[1]
            length2 = dx*dx + dy*dy
            t = max(0.0, min(1.0, -(a[0]*dx+a[1]*dy)/length2)) if length2 else 0
            return math.hypot(a[0]+t*dx, a[1]+t*dy)
        if any(distance_to_segment(a, b) <= bore_radius
               for loop in loops[1:] for a, b in zip(loop, loop[1:]+loop[:1])):
            raise ValueError("Shaft bore is too large for the hub")
        loops.append(bore_loop)
        # Limit angular step even when the blade's resolution is low.
        vertical_steps = max(vertical_steps, math.ceil(height / bore_pitch * 72))
    points = [p for loop in loops for p in loop]
    if len(set(points)) != len(points):
        raise ValueError("Boundary vertices must be distinct")
    boundaries, offset = [], 0
    for loop in loops:
        boundaries.extend((offset + i, offset + (i + 1) % len(loop))
                          for i in range(len(loop)))
        offset += len(loop)
    def cap_triangles(loops):
        points = [p for loop in loops for p in loop]
        triangles = list(triangulate(loops))
        counts = {}
        normalized = []
        for tri in triangles:
            a, b, c = (points[i] for i in tri)
            cross = (b[0]-a[0])*(c[1]-a[1]) - (b[1]-a[1])*(c[0]-a[0])
            if abs(cross) < 1e-12:
                raise ValueError("Triangulation contains a degenerate triangle")
            tri = tuple(tri if cross > 0 else (tri[0], tri[2], tri[1]))
            normalized.append(tri)
            for i in range(3):
                edge = tuple(sorted((tri[i], tri[(i+1)%3])))
                counts[edge] = counts.get(edge, 0) + 1
        if any(counts.get(tuple(sorted(edge))) != 1 for edge in boundaries) or any(
                count not in (1, 2) for count in counts.values()) or sum(
                count == 1 for count in counts.values()) != len(boundaries):
            raise ValueError("Could not triangulate the profile boundaries")
        expected_area = sum(sum(a[0] * b[1] - b[0] * a[1]
                                for a, b in zip(loop, loop[1:] + loop[:1])) / 2
                            for loop in loops)
        triangle_area = sum(abs((points[t[1]][0]-points[t[0]][0]) * (points[t[2]][1]-points[t[0]][1])
                                - (points[t[1]][1]-points[t[0]][1]) * (points[t[2]][0]-points[t[0]][0])) / 2
                            for t in normalized)
        if expected_area <= 0 or not math.isclose(expected_area, triangle_area, rel_tol=1e-5, abs_tol=1e-8):
            raise ValueError("Triangulated caps do not match the profile area")
        return normalized
    n = len(points)
    bore_start = n - len(loops[-1]) if bore else n
    vertices = []
    for layer in range(vertical_steps + 1):
        fraction = layer / vertical_steps
        blade_angle = rotation * fraction
        shaft_angle = math.tau * height * fraction / bore_pitch if bore else 0.0
        z = height * fraction
        for i, (x, y) in enumerate(points):
            angle = shaft_angle if i >= bore_start else blade_angle
            c, sn = math.cos(angle), math.sin(angle)
            vertices.append((c*x - sn*y, sn*x + c*y, z))
    if boundary_groups is not None:
        offset = 0
        for i, loop in enumerate(loops):
            name = "outer" if i == 0 else ("bore" if bore and i == len(loops)-1 else f"opening_{i}")
            for region, base in (("propeller_bottom", 0), ("propeller_top", n * vertical_steps)):
                boundary_groups[f"{region}_{name}"] = list(range(base + offset, base + offset + len(loop)))
            offset += len(loop)
    bottom = [] if "propeller_bottom" in skip_tessellation else cap_triangles(loops)
    top_points = vertices[-n:]
    top_loops = []
    offset = 0
    for loop in loops:
        top_loops.append([(x, y) for x, y, _ in top_points[offset:offset+len(loop)]])
        offset += len(loop)
    # Blender's float tessellator can lose a boundary edge at particular
    # orientations. A rigid rotation preserves topology and avoids that case.
    top = []
    for attempt in range(0 if "propeller_top" in skip_tessellation else 12):
        angle = attempt * 0.113
        c, sn = math.cos(angle), math.sin(angle)
        trial = [[(c*x-sn*y, sn*x+c*y) for x, y in loop] for loop in top_loops]
        try:
            top = cap_triangles(trial)
            break
        except ValueError:
            if attempt == 11:
                raise
    faces = [tuple(reversed(tri)) for tri in bottom]
    faces.extend(tuple(i + n * vertical_steps for i in tri) for tri in top)
    for layer in range(vertical_steps):
        lower, upper = layer*n, (layer+1)*n
        for a, b in boundaries:
            faces.extend(((lower+a, lower+b, upper+b), (lower+a, upper+b, upper+a)))
    return vertices, faces


def revolve_profile(profile, radius_scale, height_scale, segments=64, closed=True):
    """Revolve an ordered (radius, height) profile into a surface."""
    if radius_scale <= 0 or height_scale <= 0:
        raise ValueError("Profile scales must be positive")
    vertices = [(r * radius_scale * math.cos(math.tau * (i + 0.5) / segments),
                 r * radius_scale * math.sin(math.tau * (i + 0.5) / segments),
                 z * height_scale)
                for r, z in profile for i in range(segments)]
    faces = []
    count = len(profile) if closed else len(profile) - 1
    for j in range(count):
        k = (j + 1) % len(profile)
        for i in range(segments):
            n = (i + 1) % segments
            faces.append((j*segments+i, j*segments+n, k*segments+n, k*segments+i))
    return vertices, faces


def make_handle_and_axle(handle, axle, radius, handle_height, axle_height, pitch, triangulate, segments=64,
                         skip_tessellation=frozenset(), boundary_groups=None):
    """Create one closed mesh joining a lathed handle to a twisted axle."""
    if min(radius, handle_height, axle_height, pitch) <= 0:
        raise ValueError("Handle and shaft dimensions must be positive")
    scale = radius / 4.0
    vertices, faces = revolve_profile(handle, scale, handle_height / 40.0, segments, False)
    faces.append(tuple(reversed(range(segments))))
    # Tessellate the annular shoulder, retaining the exact boundary vertices.
    ring = [(vertices[(len(handle)-1)*segments+i][0],
             vertices[(len(handle)-1)*segments+i][1]) for i in range(segments)]
    outline = [(x*scale, y*scale) for x, y in axle]
    # Remove points on straight runs before tessellation to avoid degenerate caps.
    while True:
        kept = []
        for i, b in enumerate(outline):
            a, c = outline[i-1], outline[(i+1) % len(outline)]
            cross = (b[0]-a[0])*(c[1]-b[1]) - (b[1]-a[1])*(c[0]-b[0])
            if abs(cross) > 1e-10 or (b[0]-a[0])*(c[0]-b[0]) + (b[1]-a[1])*(c[1]-b[1]) < 0:
                kept.append(b)
        if len(kept) == len(outline):
            break
        outline = kept
    area = sum(a[0]*b[1]-b[0]*a[1] for a,b in zip(outline, outline[1:]+outline[:1]))
    if area < 0:
        outline.reverse()
    shoulder = [ring, list(reversed(outline))]
    # Keep the last 10 units smooth even when the pitch needs few twist layers.
    # Short shafts taper over their entire length, starting at full width.
    taper_length = min(10.0, axle_height)
    taper_start = axle_height - taper_length
    base_steps = math.ceil(taper_start / pitch * 72)
    taper_steps = max(12, math.ceil(taper_length / pitch * 72))
    heights = ([taper_start * i / base_steps for i in range(base_steps)]
               if base_steps else [])
    heights += [taper_start + taper_length * i / taper_steps
                for i in range(taper_steps + 1)]
    steps = len(heights) - 1
    start = len(vertices)
    for z in heights:
        t = max(0.0, min(1.0, (z - taper_start) / taper_length))
        width = 1.0 - 0.25 * (t * t * (3.0 - 2.0 * t))
        angle = math.tau * z / pitch
        c, s = math.cos(angle), math.sin(angle)
        vertices.extend((width*(c*x-s*y), width*(s*x+c*y), handle_height+z)
                        for x,y in outline)
    n = len(outline)
    mapping = list(range((len(handle)-1)*segments, len(handle)*segments)) + [start+i for i in reversed(range(n))]
    if boundary_groups is not None:
        boundary_groups["handle_shoulder_outer"] = mapping[:segments]
        boundary_groups["handle_shoulder_inner"] = mapping[segments:]
        boundary_groups["shaft_tip"] = list(range(start + steps*n, start + (steps+1)*n))
    if "handle_shoulder" not in skip_tessellation:
        faces.extend(tuple(mapping[i] for i in tri) for tri in triangulate(shoulder))
    for layer in range(steps):
        for i in range(n):
            j = (i+1) % n
            a, b = start+layer*n+i, start+layer*n+j
            faces.append((a, b, b+n, a+n))
    cap = [] if "shaft_tip" in skip_tessellation else list(triangulate([outline]))
    faces.extend(tuple(start+steps*n+i for i in tri) for tri in cap)
    return vertices, faces


@dataclass
class PropellerParameters:
    """Inputs for the three-part generator; dimensions use Blender units."""
    bore_radius: float = 4
    bore_pitch: float = 50
    make_handle: bool = False
    make_pusher: bool = False
    handle_height: float = 40
    axle_height: float = 100
    height: float = 8
    vertical_steps: int = 40
    rotation: float = math.radians(22)
    inside_radius: float = 10
    outside_radius: float = 80
    inside_fillet_radius: float = 3
    outside_fillet_radius: float = 4
    ring_width: float = 1.3
    blade_width: float = 1.3
    num_blades: int = 5
    outside_points: int = 360
    inside_points: int = 60
    fillet_points: int = 7
    spoke_segments: int = 80
    twist: float = 0
    use_twist_start: bool = False
    twist_start_radius: float = 10
    twist_spokes_only: bool = False


TESSELLATION_REGIONS = frozenset({"propeller_bottom", "propeller_top", "handle_shoulder", "shaft_tip"})


def generate_parts(p, triangulate, *, skip_tessellation=frozenset(), boundary_groups=None):
    """Return (name, vertices, faces, z_offset) for each requested part.

    triangulate accepts loops of 2D points and returns triples of indices into
    the concatenated loops, matching Blender's tessellate_polygon interface.
    Angles are in radians. The caller applies z_offset and object transforms.
    skip_tessellation may contain propeller_bottom, propeller_top,
    handle_shoulder, and shaft_tip. These regions remain open. If supplied,
    boundary_groups is populated with vertex-index lists per part and loop.
    """
    if set(skip_tessellation) - TESSELLATION_REGIONS:
        raise ValueError("Unknown tessellation region")
    propeller_groups = {} if boundary_groups is not None else None
    handle_groups = {} if boundary_groups is not None else None
    if boundary_groups is not None:
        boundary_groups.clear()
    outer, holes = generate_profile(
        inside_radius=p.inside_radius, outside_radius=p.outside_radius,
        inside_fillet_radius=p.inside_fillet_radius,
        outside_fillet_radius=p.outside_fillet_radius,
        ring_width=p.ring_width, blade_width=p.blade_width,
        num_blades=p.num_blades, outside_points=p.outside_points,
        inside_points=p.inside_points, fillet_points=p.fillet_points,
        spoke_segments=p.spoke_segments, twist=Radians(p.twist),
        twist_start_radius=p.twist_start_radius if p.use_twist_start else None,
        twist_spokes_only=p.twist_spokes_only)
    vertices, faces = extrude_profile(outer, holes, p.height, p.vertical_steps,
                                      p.rotation, triangulate,
                                      bore=[Point(x*p.bore_radius/4, y*p.bore_radius/4) for x, y in SHAFT_PROFILE],
                                      bore_pitch=p.bore_pitch, skip_tessellation=skip_tessellation,
                                      boundary_groups=propeller_groups)
    objects = [("Propeller", vertices, faces, 0)]
    if boundary_groups is not None:
        boundary_groups["Propeller"] = propeller_groups
    if p.make_handle:
        v, f = make_handle_and_axle(HANDLE_PROFILE, AXLE_PROFILE, p.bore_radius,
                                   p.handle_height, p.axle_height, p.bore_pitch, triangulate,
                                   skip_tessellation=skip_tessellation, boundary_groups=handle_groups)
        objects.append(("Handle and Shaft", v, f, 0))
        if boundary_groups is not None:
            boundary_groups["Handle and Shaft"] = handle_groups
    if p.make_pusher:
        v, f = revolve_profile(PUSHER_PROFILE, p.bore_radius/4, p.handle_height/40)
        objects.append(("Pusher", v, f, p.handle_height - max(z for _, z in PUSHER_PROFILE) * p.handle_height/40))
    return objects
