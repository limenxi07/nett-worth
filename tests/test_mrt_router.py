"""Seam: a small hand-made network in, minutes between its stations out.

Each expected time is worked out by hand in the test. Unless a test says otherwise, a wait is
3 minutes, a transfer walk is 4 minutes, and trains do not pause at stations.
"""

from collections.abc import Mapping
from dataclasses import replace

import pytest

from nettworth.mrt_router import END, START, Network, Stop, fastest_route, travel_minutes


def network(
    lines: dict[str, str],
    stop_seconds: int = 0,
    transfers: Mapping[tuple[str, str], int] | None = None,
) -> Network:
    """Lines written as "A B C". A station's code is its line and name, such as RedA.

    Transfers are those that do not take 4 minutes.
    """
    made = Network(
        lines={
            line: tuple(Stop(f"{line}{name}", name) for name in names.split())
            for line, names in lines.items()
        },
        stop_seconds=stop_seconds,
        wait_seconds=180,
        longest_walk_seconds=720,
    )
    usual = {name: 240 for *_, name in made.transfers}
    return replace(made, transfer_seconds={**usual, **(transfers or {})})


def both_ways(rides: dict[str, int]) -> dict[str, int]:
    """These rides, taking as long the other way unless that is given too."""
    return {"-".join(reversed(ride.split("-"))): one for ride, one in rides.items()} | rides


def minutes(
    network: Network,
    rides: dict[str, int],
    start: str,
    end: str,
    walks: dict[str, dict[str, int]] | None = None,
) -> int | None:
    names, table = travel_minutes(network, both_ways(rides), walks or {})
    return table[names.index(start)][names.index(end)]


ONE_LINE = network({"Red": "A B C"})
ONE_LINE_RIDES = {"RedA-RedB": 120, "RedB-RedC": 300}


def test_one_train_is_one_wait_and_the_rides() -> None:
    assert minutes(ONE_LINE, ONE_LINE_RIDES, "A", "C") == 3 + 2 + 5


def test_trains_run_in_both_directions() -> None:
    assert minutes(ONE_LINE, ONE_LINE_RIDES, "C", "A") == 3 + 5 + 2


def test_a_station_is_no_time_from_itself() -> None:
    assert minutes(ONE_LINE, ONE_LINE_RIDES, "B", "B") == 0


def test_a_train_pauses_only_at_the_stations_it_passes_through() -> None:
    pausing = network({"Red": "A B C D"}, stop_seconds=60)
    rides = {"RedA-RedB": 120, "RedB-RedC": 120, "RedC-RedD": 120}
    assert minutes(pausing, rides, "A", "B") == 3 + 2
    assert minutes(pausing, rides, "A", "D") == 3 + 2 + 1 + 2 + 1 + 2


# Red runs A-X-B, and Blue runs C-X-D. X is an interchange.
CROSS = {"Red": "A X B", "Blue": "C X D"}
CROSS_RIDES = {"RedA-RedX": 120, "RedX-RedB": 120, "BlueC-BlueX": 300, "BlueX-BlueD": 60}


def test_changing_lines_adds_a_transfer_and_a_second_wait() -> None:
    assert minutes(network(CROSS), CROSS_RIDES, "A", "D") == (3 + 2) + (4 + 3 + 1)


def test_a_transfer_can_take_longer_one_way_than_the_other() -> None:
    uneven = network(CROSS, transfers={("RedX", "BlueX"): 60, ("BlueX", "RedX"): 360})
    assert minutes(uneven, CROSS_RIDES, "A", "D") == (3 + 2) + (1 + 3 + 1)
    assert minutes(uneven, CROSS_RIDES, "D", "A") == (3 + 1) + (6 + 3 + 2)


def test_changing_lines_does_not_count_a_pause_at_the_interchange() -> None:
    pausing = network(CROSS, stop_seconds=60)
    assert minutes(pausing, CROSS_RIDES, "A", "D") == (3 + 2) + (4 + 3 + 1)
    assert minutes(pausing, CROSS_RIDES, "A", "B") == 3 + 2 + 1 + 2


def test_starting_or_ending_at_an_interchange_needs_no_transfer() -> None:
    crossing = network(CROSS)
    assert minutes(crossing, CROSS_RIDES, "X", "B") == 3 + 2
    assert minutes(crossing, CROSS_RIDES, "X", "D") == 3 + 1
    assert minutes(crossing, CROSS_RIDES, "A", "X") == 3 + 2
    assert minutes(crossing, CROSS_RIDES, "C", "X") == 3 + 5


# Red goes A-M-Z slowly. Blue goes A-Z directly. Which is faster depends on the rides.
def test_the_fastest_line_is_used_not_the_one_with_fewest_stops() -> None:
    two_ways = network({"Red": "A M Z", "Blue": "A Z"})
    slow_direct = {"RedA-RedM": 120, "RedM-RedZ": 120, "BlueA-BlueZ": 600}
    fast_direct = {**slow_direct, "BlueA-BlueZ": 60}
    assert minutes(two_ways, slow_direct, "A", "Z") == 3 + 2 + 2
    assert minutes(two_ways, fast_direct, "A", "Z") == 3 + 1


# Staying on Red from A to D takes 3 + 30. Changing to Blue at B and back at C takes less.
def test_two_changes_are_worth_it_only_if_they_save_time() -> None:
    lines = network({"Red": "A B C D", "Blue": "B C"})
    rides = {"RedA-RedB": 60, "RedB-RedC": 1200, "RedC-RedD": 60, "BlueB-BlueC": 120}
    assert minutes(lines, rides, "A", "D") == (3 + 1) + (4 + 3 + 2) + (4 + 3 + 1)
    assert minutes(lines, {**rides, "RedB-RedC": 600}, "A", "D") == 3 + 1 + 10 + 1


def test_a_loop_is_ridden_the_shorter_way_round() -> None:
    loop = network({"Loop": "T A B C T"})
    rides = {"LoopT-LoopA": 60, "LoopA-LoopB": 60, "LoopB-LoopC": 60, "LoopC-LoopT": 60}
    assert minutes(loop, rides, "T", "C") == 3 + 1
    assert minutes(loop, rides, "A", "C") == 3 + 2


def test_a_station_with_no_way_there_has_no_time() -> None:
    apart = network({"Red": "A B", "Blue": "C D"})
    rides = {"RedA-RedB": 120, "BlueC-BlueD": 120}
    assert minutes(apart, rides, "A", "D") is None
    assert minutes(apart, rides, "C", "D") == 3 + 2


@pytest.mark.parametrize(("ride", "expected"), [(89, 4), (90, 5)])
def test_only_the_total_is_rounded_to_a_whole_minute(ride: int, expected: int) -> None:
    assert minutes(ONE_LINE, {**ONE_LINE_RIDES, "RedA-RedB": ride}, "A", "B") == expected


def test_a_missing_ride_time_is_an_error_not_a_guess() -> None:
    with pytest.raises(KeyError, match="RedB|RedC"):
        travel_minutes(ONE_LINE, both_ways({"RedA-RedB": 120}), {})


def test_the_fastest_route_is_every_platform_on_the_way() -> None:
    assert fastest_route(network(CROSS), both_ways(CROSS_RIDES), {}, "A", "D") == [
        (START, "A"),
        ("Red", "A"),
        ("Red", "X"),
        ("Blue", "X"),
        ("Blue", "D"),
        (END, "D"),
    ]


def test_two_lines_at_an_interchange_can_have_their_own_transfer_time() -> None:
    three = network(
        {**CROSS, "Green": "E X"},
        transfers={("RedX", "BlueX"): 60, ("RedX", "GreenX"): 540, ("BlueX", "GreenX"): 540},
    )
    rides = {**CROSS_RIDES, "GreenE-GreenX": 120}
    assert minutes(three, rides, "A", "D") == 5 + (1 + 3 + 1)
    assert minutes(three, rides, "A", "E") == 5 + (9 + 3 + 2)


# Trains from T go up to X, then round the loop A-B-C one way or the other, and never straight
# across X from C to A. Bukit Panjang's do this. T-X is ridden in both lists, A-B-C in opposite ways.
def test_a_line_can_be_listed_twice_for_trains_that_go_different_ways() -> None:
    t, x, a, b, c = (Stop(name, name) for name in "TXABC")
    loop = Network({"One way": (t, x, a, b, c), "Other way": (t, x, c, b, a)}, 0, 180, 0)
    # The platforms are shared, so the two ways go by their names.
    assert {name for *_, name in loop.transfers} == {
        ("One way", "Other way"),
        ("Other way", "One way"),
    }
    loop = replace(loop, transfer_seconds={name: 240 for *_, name in loop.transfers})
    rides = {"T-X": 60, "X-A": 60, "A-B": 60, "B-C": 60, "X-C": 60}
    assert len(loop.rides) == 5 * 2
    assert minutes(loop, rides, "T", "A") == minutes(loop, rides, "T", "C") == 3 + 1 + 1
    assert minutes(loop, rides, "A", "C") == 3 + 1 + 1  # through B, not across X


def test_a_line_can_have_its_own_wait() -> None:
    slow = replace(network(CROSS), wait_seconds_on={"Blue": 600})
    assert minutes(slow, CROSS_RIDES, "A", "B") == 3 + 2 + 2
    assert minutes(slow, CROSS_RIDES, "C", "X") == 10 + 5
    assert minutes(slow, CROSS_RIDES, "A", "D") == (3 + 2) + (4 + 10 + 1)


# Red runs A-B-C and Blue runs P-Q. They do not meet, but B is a short walk from P.
APART = network({"Red": "A B C", "Blue": "P Q"})
APART_RIDES = {"RedA-RedB": 120, "RedB-RedC": 120, "BlueP-BlueQ": 120}


def test_a_journey_can_start_or_end_on_foot_or_need_no_train() -> None:
    walks = {"B": {"P": 360}, "A": {"B": 240}}
    assert minutes(APART, APART_RIDES, "A", "P", walks) == (3 + 2) + 6
    assert minutes(APART, APART_RIDES, "P", "A", walks) == 6 + (3 + 2)
    assert minutes(APART, APART_RIDES, "A", "B", walks) == 4  # quicker than waiting for a train
    assert fastest_route(APART, both_ways(APART_RIDES), walks, "A", "P") == [
        (START, "A"),
        ("Red", "A"),
        ("Red", "B"),
        (END, "P"),
    ]


def test_there_is_no_walk_between_two_trains() -> None:
    assert minutes(APART, APART_RIDES, "A", "Q", {"B": {"P": 360}}) is None


def test_a_walk_longer_than_the_longest_allowed_is_not_used() -> None:
    walks = {"B": {"P": 721}}
    assert minutes(APART, APART_RIDES, "B", "P", walks) is None
    assert minutes(APART, APART_RIDES, "B", "P", {"B": {"P": 720}}) == 12


def test_a_train_can_take_longer_one_way_than_the_other() -> None:
    rides = {"RedA-RedB": 120, "RedB-RedA": 240, "RedB-RedC": 120, "BlueP-BlueQ": 120}
    assert minutes(APART, rides, "A", "B") == 3 + 2
    assert minutes(APART, rides, "B", "A") == 3 + 4
