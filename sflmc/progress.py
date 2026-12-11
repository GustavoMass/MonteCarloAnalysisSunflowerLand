"""Chapter progress: Duende Caps and track points against your goals, from the farm's own counters.

Game rules (sunflower-land):
  * "Duende Cap Collected" (farm activity) counts caps from deliveries, chores, board bounties,
    the weekly bounty bonus and daily rewards. Track milestone caps go straight to the inventory
    and are not in it (claimTrackMilestone.ts), so the daily average here never includes them.
  * "<chapter> Points Earned": 5 per cap from deliveries and bounties, 3 per cap from chores,
    10 per coin or flower delivery (tracks.ts getChapterTaskPoints, deliver.ts).
  * Track milestones (tracks.ts): caps on the free and the VIP track, claimed in order
    ("<chapter> free/premium Milestone Claimed").
  * Auction week (claimBountyBonus.ts NO_BONUS_BOUNTIES_WEEK): no board caps, no weekly bonus;
    deliveries go on.

Projection: the last `window_days` days' rate goes on until the chapter ends; in the auction week
only the delivery part of it (deliveries a day x caps per delivery from the ticket plan).
"""
import datetime as dt

DAY = 86400 * 1000


def _ms(iso):
    return int(dt.datetime.fromisoformat(iso.replace("Z", "+00:00")).timestamp() * 1000)


def _row_ms(row, tz_h):
    t = dt.datetime.strptime(row["at"], "%Y-%m-%d %H:%M").replace(tzinfo=dt.timezone(dt.timedelta(hours=tz_h)))
    return int(t.timestamp() * 1000)


def add_row(history, farm_d, keys):
    """Today's counters into the history (one row per local day, the latest run wins)."""
    a = farm_d.get("activity", {})
    at = farm_d.get("fetched")
    if not at or not a.get(keys["caps"]):
        return history
    row = {"at": at, **{k: a.get(v, 0) for k, v in keys.items()}}
    rows = [r for r in history.get("rows", []) if r["at"][:10] != at[:10]] + [row]
    history["rows"] = sorted(rows, key=lambda r: r["at"])
    return history


def track_caps(track, free, premium, vip=True):
    ms = track["milestones"]
    return sum(m["free_caps"] for m in ms[:free]) + (sum(m["premium_caps"] for m in ms[:premium]) if vip else 0)


def reached_caps(track, points, vip=True):
    """Caps from every milestone at or below these points (claimed or not)."""
    return sum(m["free_caps"] + (m["premium_caps"] if vip else 0) for m in track["milestones"] if m["points"] <= points)


def _rate(rows, tz_h, key, since_ms):
    base = [r for r in rows if _row_ms(r, tz_h) <= since_ms] or rows[:1]
    a, b = base[-1], rows[-1]
    days = (_row_ms(b, tz_h) - _row_ms(a, tz_h)) / DAY
    return (b[key] - a[key]) / days if days > 0 else 0.0, days


def per_delivery(npcs):
    """Caps per ticket delivery, weighted by how often you deliver to each NPC (ticket plan)."""
    xs = [(n["per_delivery"], n["freq"]) for n in npcs if not n.get("exclude") and n.get("freq")]
    w = sum(f for _, f in xs)
    return sum(p * f for p, f in xs) / w if w else 0.0


def evaluate(history, track, goals, npcs, tz_h=-3, vip=True, window_days=14):
    rows = history.get("rows", [])
    if not rows:
        return None
    last = rows[-1]
    now = _row_ms(last, tz_h)
    start, end, begin = _ms(track["start"]), _ms(track["end"]), _ms(track["tasks_begin"])
    auction = _ms(track["auction_week"] + "T00:00:00Z")
    tp = track["task_points"]

    caps_rate, win = _rate(rows, tz_h, "caps", now - window_days * DAY)
    pts_rate, _ = _rate(rows, tz_h, "points", now - window_days * DAY)
    del_rate, _ = _rate(rows, tz_h, "deliveries", now - window_days * DAY)
    first = next((r for r in rows if _row_ms(r, tz_h) >= begin), rows[0])
    span = (now - _row_ms(first, tz_h)) / DAY
    caps_avg = (last["caps"] - first["caps"]) / span if span > 0 else 0.0
    pts_avg = (last["points"] - first["points"]) / span if span > 0 else 0.0

    cpd = per_delivery(npcs)
    deliv_caps = min(caps_rate, del_rate * cpd)                 # caps a day that the auction week keeps
    # board caps lost that week gave 5 points each; the weekly bonus gave none
    lost_board = max(0.0, caps_rate - deliv_caps - track.get("bounty_bonus", 0) / 7)
    deliv_pts = max(0.0, pts_rate - lost_board * tp["bounty"])
    bonus_now = track_caps(track, last["free"], last["premium"], vip)

    # day by day to the end of the chapter
    caps, pts, t = float(last["caps"]), float(last["points"]), now
    series, hit = [], {}
    total = lambda c, p: c + max(bonus_now, reached_caps(track, p, vip))  # noqa: E731
    while t < end:
        step = min(DAY, end - t)
        off = auction <= t < auction + 7 * DAY
        caps += (deliv_caps if off else caps_rate) * step / DAY
        pts += (deliv_pts if off else pts_rate) * step / DAY
        t += step
        series.append({"t": t, "caps": round(total(caps, pts)), "points": round(pts), "auction": off})
        if "caps" not in hit and total(caps, pts) >= goals["caps"]:
            hit["caps"] = t
        if "points" not in hit and pts >= goals["points"]:
            hit["points"] = t

    days_left = (end - now) / DAY
    off_left = max(0.0, (min(end, auction + 7 * DAY) - max(now, auction)) / DAY)
    normal_left = days_left - off_left
    end_pts = series[-1]["points"] if series else last["points"]
    bonus_end = max(bonus_now, reached_caps(track, end_pts, vip))
    need_caps = (goals["caps"] - last["caps"] - bonus_end - deliv_caps * off_left) / normal_left if normal_left > 0 else None
    need_pts = (goals["points"] - last["points"] - deliv_pts * off_left) / normal_left if normal_left > 0 else None
    nxt = next((m for m in track["milestones"] if m["points"] > last["points"]), None)
    hist = [{"t": _row_ms(r, tz_h), "caps": r["caps"] + track_caps(track, r.get("free", 0), r.get("premium", 0), vip),
             "points": r["points"]} for r in rows if _row_ms(r, tz_h) >= begin]
    return {
        "now": now, "start": start, "tasks_begin": begin, "end": end, "auction": auction,
        "days_left": days_left, "auction_days_left": off_left, "window_days": win,
        "caps": {"collected": last["caps"], "track_bonus": bonus_now, "total": last["caps"] + bonus_now,
                 "goal": goals["caps"], "rate": caps_rate, "avg": caps_avg, "delivery_rate": deliv_caps,
                 "per_delivery": cpd, "deliveries_day": del_rate,
                 "track_bonus_end": bonus_end, "projected": series[-1]["caps"] if series else None,
                 "need_rate": need_caps, "hit": hit.get("caps")},
        "points": {"now": last["points"], "goal": goals["points"], "rate": pts_rate, "avg": pts_avg,
                   "delivery_rate": deliv_pts, "projected": end_pts, "need_rate": need_pts, "hit": hit.get("points"),
                   "next": nxt, "claimed": {"free": last["free"], "premium": last["premium"]}},
        "history": hist, "series": series,
    }
