"""The MRT router: how many minutes it takes to get from any station to any other by train.

It works in three steps:

1. Draw the network as a graph. Each point is a platform: one line at one station. Outram Park has
   three, because changing lines there takes time. Points are joined by rides (to the next station
   on the same line) and transfers (to another line at the same station), each with its seconds.
2. From each station, find the shortest time to every platform with Dijkstra's algorithm.
3. Keep the best time for each pair of stations, in whole minutes, so the app only looks it up.

Everything is counted in seconds until the end, so that rounding errors do not add up.
"""

from collections.abc import Mapping
from dataclasses import dataclass, field
from heapq import heapify, heappop, heappush
from itertools import groupby, pairwise

Platform = tuple[str, str]  # a line and a station, such as ("East West Line", "Bedok")
Graph = dict[Platform, list[tuple[Platform, int]]]  # where you can go next, and the seconds


@dataclass(frozen=True)
class Stop:
    code: str  # such as "EW5"
    name: str  # such as "Bedok". Lines that share a name meet there.


@dataclass(frozen=True)
class Network:
    lines: Mapping[str, tuple[Stop, ...]]  # in travelling order. A loop ends where it closes.
    stop_seconds: int  # how long a train pauses at each station
    wait_seconds: int  # for each train boarded, including the first
    transfer_seconds: int  # the walk between two lines at an interchange
    transfer_seconds_at: Mapping[str, int] = field(default_factory=dict)  # where it differs

    @property
    def rides(self) -> list[tuple[Stop, Stop]]:
        """Every pair of neighbouring stations."""
        return [pair for stops in self.lines.values() for pair in pairwise(stops)]

    @property
    def boarding_seconds(self) -> int:
        """The wait for a train, less one pause.

        Every ride below includes a pause, but a journey pauses only between its rides, so each
        train taken would have one pause too many.
        """
        return self.wait_seconds - self.stop_seconds


def ride_name(start: Stop, end: Stop) -> str:
    return f"{start.code}-{end.code}"


def travel_minutes(
    network: Network, ride_seconds: Mapping[str, int]
) -> tuple[list[str], list[list[int | None]]]:
    """The names of all stations, and a row of minutes from each one to all of them, in that order.

    None means there is no way there by train.
    """
    graph = build_graph(network, ride_seconds)
    names = list(dict.fromkeys(station for _, station in graph))
    table = []
    for start in names:
        seconds, _ = shortest_times(start, graph, network.boarding_seconds)
        best = {start: 0}
        # Smallest first, so an interchange keeps its fastest line. No transfer is needed to exit.
        for (_, station), arrival in sorted(seconds.items(), key=lambda item: item[1]):
            best.setdefault(station, arrival)
        table.append([_whole_minutes(best.get(end)) for end in names])
    return names, table


def fastest_trains(
    network: Network, ride_seconds: Mapping[str, int], start: str, end: str
) -> list[tuple[Platform, Platform]]:
    """The trains to take, each as the platforms to board and leave at. Empty if there is no way."""
    graph = build_graph(network, ride_seconds)
    seconds, came_from = shortest_times(start, graph, network.boarding_seconds)
    ends = [platform for platform in seconds if platform[1] == end]
    if not ends:
        return []
    # Walk back from the end to the start, one platform at a time.
    route = [min(ends, key=lambda platform: seconds[platform])]
    while route[0] in came_from:
        route.insert(0, came_from[route[0]])
    # Each line used is one train.
    trains = [list(platforms) for _, platforms in groupby(route, key=lambda platform: platform[0])]
    return [(platforms[0], platforms[-1]) for platforms in trains]


def build_graph(network: Network, ride_seconds: Mapping[str, int]) -> Graph:
    graph: Graph = {(line, stop.name): [] for line, stops in network.lines.items() for stop in stops}

    # Rides, in both directions.
    for line, stops in network.lines.items():
        for a, b in pairwise(stops):
            seconds = ride_seconds[ride_name(a, b)] + network.stop_seconds
            graph[line, a.name].append(((line, b.name), seconds))
            graph[line, b.name].append(((line, a.name), seconds))

    # Transfers: walk to the other line, then wait for its train.
    for here in graph:
        for there in graph:
            if here[1] == there[1] and here[0] != there[0]:
                walk = network.transfer_seconds_at.get(here[1], network.transfer_seconds)
                graph[here].append((there, walk + network.boarding_seconds))
    return graph


def shortest_times(
    start: str, graph: Graph, boarding_seconds: int
) -> tuple[dict[Platform, int], dict[Platform, Platform]]:
    """Dijkstra's algorithm: the shortest time from a station to every platform it can reach.

    Also returns the platform before each one on its fastest route, to work the route out from.

    The queue holds platforms we know a way to, and always gives the one with the smallest time.
    That time is final: any other way there would go through a platform with a larger time, and no
    ride takes less than nothing. So each platform is settled once, and then we check whether going
    through it is a faster way to the platforms next to it.
    """
    # Start on every line at this station at once, so none of them costs a transfer.
    best = {platform: boarding_seconds for platform in graph if platform[1] == start}
    came_from: dict[Platform, Platform] = {}
    queue = [(seconds, platform) for platform, seconds in best.items()]
    heapify(queue)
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
