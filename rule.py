"""NSE's Nifty 50 replacement rule, written as one function."""


def select(members, outsiders, forced_out=(), ratio=1.5, cap=5):
    """Return [(in, out), ...].

    members / outsiders: {symbol: six-month average free-float market cap}.
    outsiders must already be eligible (Nifty 100 member with F&O contracts).
    forced_out: members that lost their Nifty 100 place. They are replaced by the
    largest outsiders with no 1.5x test, and do not count towards the cap.
    Every other swap pairs the largest outsider left with the smallest member left,
    and stops at the first pair that fails the 1.5x test.
    """
    queue = sorted(outsiders, key=outsiders.get, reverse=True)
    swaps = [(queue.pop(0), out) for out in sorted(forced_out, key=members.get) if queue]
    weakest = sorted((m for m in members if m not in set(forced_out)), key=members.get)
    for new, old in list(zip(queue, weakest))[:cap]:
        if outsiders[new] < ratio * members[old]:
            break
        swaps.append((new, old))
    return swaps


def nifty100_changes(rank, members, eligible_outsiders, cap=5):
    """Who leaves and joins the Nifty 100, the pool the Nifty 50 is picked from.

    rank: {symbol: rank by six-month average full market cap}, 1 = largest.
    Members beyond rank 110 can leave and outsiders at rank 90 or better can join,
    furthest past the line first, one for one, at most five per review.
    A Nifty 50 member that leaves here loses its Nifty 50 place as well.
    """
    leaving = sorted((s for s in members if rank[s] > 110), key=rank.get, reverse=True)
    joining = sorted((s for s in eligible_outsiders if rank[s] <= 90), key=rank.get)
    n = min(cap, len(leaving), len(joining))
    return leaving[:n], joining[:n]
