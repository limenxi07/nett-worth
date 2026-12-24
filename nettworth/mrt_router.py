"""The MRT router: how many minutes it takes to get from any station to any other by train.

It works in three steps:

1. Draw the network as a graph. Each point is a platform: one line at one station. Outram Park has
   three, because changing lines there takes time. Each station also has a point to start from and
   one to end at. Points are joined, each with its seconds, by
   - rides, to the next station on the same line,
   - transfers, to another line at the same station,
   - boarding, from the start to a platform there, or a walk away at a station nearby, and
   - leaving, from a platform to the end there, or a walk away at a station nearby.
   So a journey can begin or finish with a walk between two stations, but never has one between two
   trains: we have no good time for going out of one station and into another.
2. From each start, find the shortest time to every point with Dijkstra's algorithm.
3. Keep the best time for each pair of stations, in whole minutes, so the app only looks it up.

Everything is counted in seconds until the end, so that rounding errors do not add up.
"""

from collections.abc import Mapping
from dataclasses import dataclass, field
from heapq import heappop, heappush
from itertools import pairwise, permutations

Platform = tuple[str, str]  # a line and a station, such as ("East West Line", "Bedok")
START, END = "Start", "End"  # the "lines" of the points where journeys start and end
Graph = dict[Platform, list[tuple[Platform, int]]]  # where you can go next, and the seconds
# Seconds on foot from a station to others nearby. Each pair is listed once.
Walks = Mapping[str, Mapping[str, int]]


@dataclass(frozen=True)
class Stop:
    code: str  # such as "EW5"
    name: str  # such as "Bedok". Lines that share a name meet there.


@dataclass(frozen=True)
class Network:
    # Each line is a way trains run without anyone changing. If a line's trains go different ways, it
    # is here once for each. A loop that trains go round and round ends where it started.
    lines: Mapping[str, tuple[Stop, ...]]
    stop_seconds: int  # how long a train pauses at each station
    wait_seconds: int  # for each train boarded, including the first
    transfer_seconds: int  # the walk between two lines at an interchange
    longest_walk_seconds: int  # between two stations
    wait_seconds_on: Mapping[str, int] = field(default_factory=dict)  # lines where it differs
    transfer_seconds_at: Mapping[str, int] = field(default_factory=dict)  # where it differs
    # Where it differs again for two of the lines there: the station and those lines.
    transfer_seconds_between: Mapping[tuple[str, frozenset[str]], int] = field(default_factory=dict)

    @property
    def rides(self) -> list[tuple[Stop, Stop]]:
        """Every ride from a station to the next, in both directions: they can take different times.

        Each is listed once, even if two lines share it.
        """
        pairs = [pair for stops in self.lines.values() for pair in pairwise(stops)]
        return list(dict.fromkeys(ride for a, b in pairs for ride in ((a, b), (b, a))))

    def transfer_walk(self, station: str, line: str, other: str) -> int:
        usual = self.transfer_seconds_at.get(station, self.transfer_seconds)
        return self.transfer_seconds_between.get((station, frozenset({line, other})), usual)

    def wait(self, line: str) -> int:
        return self.wait_seconds_on.get(line, self.wait_seconds)

    def boarding(self, line: str) -> int:
        """The wait for a train, less one pause.

        Every ride below includes a pause, but a journey pauses only between its rides, so each
        train taken would have one pause too many.
        """
        return self.wait(line) - self.stop_seconds


def ride_name(start: Stop, end: Stop) -> str:
    return f"{start.code}-{end.code}"


def back(ride: str) -> str:
    """The same ride the other way."""
    start, end = ride.split("-")
    return f"{end}-{start}"


def travel_minutes(
    network: Network, ride_seconds: Mapping[str, int], walk_seconds: Walks
) -> tuple[list[str], list[list[int | None]]]:
    """The names of all stations, and a row of minutes from each one to all of them, in that order.

    None means there is no way there.
    """
    graph = build_graph(network, ride_seconds, walk_seconds)
    names = [station for line, station in graph if line == START]
    table = []
    for start in names:
        seconds, _ = shortest_times((START, start), graph)
        table.append([_whole_minutes(seconds.get((END, end))) for end in names])
    return names, table


def fastest_route(
    network: Network, ride_seconds: Mapping[str, int], walk_seconds: Walks, start: str, end: str
) -> list[Platform]:
    """Every point on the way, from the start to the end."""
    graph = build_graph(network, ride_seconds, walk_seconds)
    _, came_from = shortest_times((START, start), graph)
    # Go back from the end to the start, one point at a time.
    route = [(END, end)]
    while route[0] in came_from:
        route.insert(0, came_from[route[0]])
    return route


def build_graph(network: Network, ride_seconds: Mapping[str, int], walk_seconds: Walks) -> Graph:
    at: dict[str, list[str]] = {}  # the lines at each station
    for line, stops in network.lines.items():
        for stop in stops:
            if line not in at.setdefault(stop.name, []):  # a loop ends where it started
                at[stop.name].append(line)
    graph: Graph = {
        (line, station): [] for station, lines in at.items() for line in (START, *lines, END)
    }

    # Rides, in both directions.
    for line, stops in network.lines.items():
        for one, other in pairwise(stops):
            for start, end in ((one, other), (other, one)):
                seconds = ride_seconds[ride_name(start, end)] + network.stop_seconds
                graph[line, start.name].append(((line, end.name), seconds))

    # Transfers: walk to the other line, then wait for its train.
    for station, lines in at.items():
        for line, new in permutations(lines, 2):
            walk = network.transfer_walk(station, line, new)
            graph[line, station].append(((new, station), walk + network.boarding(new)))

    # Boarding and leaving: here with no walk, or at a station nearby, in both directions.
    walks = [(station, station, 0) for station in at]
    for a, nearby in walk_seconds.items():
        for b, seconds in nearby.items():
            if a in at and b in at and seconds <= network.longest_walk_seconds:
                walks += [(a, b, seconds), (b, a, seconds)]
    for here, there, walk in walks:
        graph[START, here].append(((END, there), walk))
        for line in at[there]:
            graph[START, here].append(((line, there), walk + network.boarding(line)))
        for line in at[here]:
            graph[line, here].append(((END, there), walk))
    return graph


def shortest_times(
    start: Platform, graph: Graph
) -> tuple[dict[Platform, int], dict[Platform, Platform]]:
    """Dijkstra's algorithm: the shortest time from one point to every point it can reach.

    Also returns the point before each one on its fastest route, to work the route out from.

    The queue holds points we know a way to, and always gives the one with the smallest time. That
    time is final: any other way there would go through a point with a larger time, and nothing
    takes less than no time. So each point is settled once, and then we check whether going through
    it is a faster way to the points next to it.
    """
    best = {start: 0}
    came_from: dict[Platform, Platform] = {}
    queue = [(0, start)]
    while queue:
        seconds, platform = heappop(queue)
        if seconds > best[platform]:  # we have since found a faster way here
            continue
        for neighbour, extra in graph[platform]:
            arrival = seconds + extra
            if neighbour not in best or arrival < best[neighbour]:
                best[neighbour] = arrival
                came_from[neighbour] = platform
                heappush(queue, (arrival, neighbour))
    return best, came_from


def _whole_minutes(seconds: int | None) -> int | None:
    return None if seconds is None else (seconds + 30) // 60  # half a minute rounds up
