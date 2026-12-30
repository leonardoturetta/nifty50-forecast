"""Uses the averages NSE printed in its own notices, so these check the rule alone."""
from rule import nifty100_changes, select


def test_feb_2025_two_swaps_then_stop():
    members = {"BPCL": 60928, "BRITANNIA": 64151, "HEROMOTOCO": 64181, "EICHERMOT": 66764}
    outsiders = {"ZOMATO": 169837, "JIOFIN": 104387, "INDIGO": 86688, "HAL": 82993}
    assert select(members, outsiders) == [("ZOMATO", "BPCL"), ("JIOFIN", "BRITANNIA")]


def test_aug_2025_forced_exits_skip_the_ratio():
    members = {"HEROMOTOCO": 52336, "INDUSINDBK": 55270, "ADANIENT": 62665, "APOLLOHOSP": 69203}
    outsiders = {"INDIGO": 113908, "MAXHEALTH": 84555, "HAL": 82531, "DIVISLAB": 78577}
    got = select(members, outsiders, forced_out=["HEROMOTOCO", "INDUSINDBK"])
    assert got == [("INDIGO", "HEROMOTOCO"), ("MAXHEALTH", "INDUSINDBK")]


def test_aug_2026_one_swap():
    members = {"WIPRO": 55930, "HDFCLIFE": 65666, "TATACONSUM": 73054}
    outsiders = {"BSE": 140879, "TVSMOTOR": 84566, "DIVISLAB": 82930}
    assert select(members, outsiders) == [("BSE", "WIPRO")]


def test_exactly_one_and_a_half_times_counts():
    assert select({"A": 100}, {"B": 150}) == [("B", "A")]
    assert select({"A": 100}, {"B": 149.9}) == []


def test_yearly_cap():
    members = {f"m{i}": 1 for i in range(9)}
    outsiders = {f"o{i}": 10 for i in range(9)}
    assert len(select(members, outsiders)) == 5


def test_nifty100_takes_the_worst_five_only():
    # Sep 2026: seven members ranked beyond 110, NSE removed five. Max Healthcare (111) survived.
    rank = dict(MAXHEALTH=111, ZYDUSLIFE=112, MAZDOCK=114, UNITDSPR=115, INDHOTEL=116, LODHA=117, RECLTD=121, SHREECEM=122,
                VAML=49, BSE=68, POWERINDIA=77, IDEA=80, POLYCAB=82, BHEL=90)
    out, new = nifty100_changes(rank, list(rank)[:8], list(rank)[8:])
    assert set(out) == {"UNITDSPR", "INDHOTEL", "LODHA", "RECLTD", "SHREECEM"}
    assert set(new) == {"VAML", "BSE", "POWERINDIA", "IDEA", "POLYCAB"}


def test_nifty100_is_one_for_one():
    out, new = nifty100_changes({"A": 130, "B": 120, "C": 50}, ["A", "B"], ["C"])
    assert (out, new) == (["A"], ["C"])
