from __future__ import annotations

from collections import defaultdict
from typing import Any, Dict, Iterable, List, Mapping, Optional, Tuple

from sleeper_client import SleeperClient


def _roster_owner_lookup(
    rosters: Iterable[Dict], users: Iterable[Dict]
) -> Dict[int, Tuple[str, str]]:
    owners = {user.get("user_id"): user.get("display_name") or user.get("username") for user in users}
    lookup: Dict[int, Tuple[str, str]] = {}
    for roster in rosters:
        roster_id = roster.get("roster_id")
        owner_id = roster.get("owner_id")
        if roster_id is not None:
            lookup[roster_id] = (str(owner_id) if owner_id is not None else "", owners.get(owner_id, "Unknown"))
    return lookup


def _rostered_player_ids(rosters: Iterable[Dict]) -> Dict[str, str]:
    rostered: Dict[str, str] = {}
    for roster in rosters:
        owner_id = roster.get("owner_id")
        for key in ("players", "reserve", "taxi"):
            for player_id in roster.get(key, []) or []:
                rostered[str(player_id)] = str(owner_id) if owner_id is not None else ""
    return rostered


def summarize_weekly_matchups(league_id: str, week: int, client: SleeperClient) -> Dict:
    """Return matchup summaries for a specific week.

    The response groups each matchup (two rosters) together with their owner names and scores.
    """

    users = list(client.get_league_users(league_id))
    rosters = list(client.get_league_rosters(league_id))
    matchups = list(client.get_matchups(league_id, week))

    roster_lookup = _roster_owner_lookup(rosters, users)
    grouped_matchups: Dict[int, List[Dict]] = defaultdict(list)
    for row in matchups:
        matchup_id = row.get("matchup_id", 0)
        grouped_matchups[int(matchup_id)].append(row)

    summaries: List[Dict] = []
    league_top_scores: List[Tuple[float, str]] = []
    for matchup_id, entries in sorted(grouped_matchups.items()):
        teams = []
        for entry in entries:
            roster_id = entry.get("roster_id")
            owner_id, owner_name = roster_lookup.get(roster_id, ("", "Unknown"))
            points = float(entry.get("points", 0.0))
            league_top_scores.append((points, owner_name))
            teams.append(
                {
                    "roster_id": roster_id,
                    "owner_id": owner_id,
                    "owner_name": owner_name,
                    "points": points,
                    "starters_points": sum(entry.get("starters_points", [])),
                    "players": entry.get("players", []),
                    "starters": entry.get("starters", []),
                }
            )

        sorted_teams = sorted(teams, key=lambda t: t["points"], reverse=True)
        winner = sorted_teams[0] if sorted_teams else None
        loser = sorted_teams[-1] if len(sorted_teams) > 1 else None

        summaries.append(
            {
                "matchup_id": matchup_id,
                "teams": teams,
                "winner": winner,
                "loser": loser,
                "margin": (winner["points"] - loser["points"]) if winner and loser else None,
            }
        )

    top_scores = sorted(league_top_scores, key=lambda t: t[0], reverse=True)

    return {
        "league_id": league_id,
        "week": week,
        "matchups": summaries,
        "total_matchups": len(summaries),
        "top_scores": top_scores[:5],
        "low_scores": list(reversed(top_scores[-5:])),
    }


def top_weekly_players(
    week: int,
    client: SleeperClient,
    league_id: Optional[str] = None,
    position: Optional[str] = None,
    availability: str = "all",
    limit: int = 25,
) -> Dict:
    """Return the highest scoring players for a given week with optional filters."""

    stats = list(client.get_weekly_stats(week))
    players = client.get_players()

    rostered_lookup: Mapping[str, str] = {}
    if league_id:
        rostered_lookup = _rostered_player_ids(client.get_league_rosters(league_id))

    def is_available(player_id: str) -> bool:
        if availability == "available":
            return player_id not in rostered_lookup
        if availability == "unavailable":
            return player_id in rostered_lookup
        return True

    def choose_points(row: Mapping[str, Any]) -> float:
        for key in ("pts_ppr", "pts_half_ppr", "pts_standard", "fantasy_points_ppr"):
            value = row.get(key)
            if value is not None:
                try:
                    return float(value)
                except (TypeError, ValueError):
                    continue
        return 0.0

    leaderboard: List[Dict[str, Any]] = []
    for row in stats:
        player_id = str(row.get("player_id"))
        if not player_id or not is_available(player_id):
            continue

        meta = players.get(player_id, {})
        player_position = meta.get("position")
        if position and player_position != position:
            continue

        leaderboard.append(
            {
                "player_id": player_id,
                "name": meta.get("full_name") or meta.get("first_name") or meta.get("last_name") or "Unknown",
                "position": player_position,
                "team": meta.get("team"),
                "points_ppr": choose_points(row),
                "owned_by": rostered_lookup.get(player_id),
            }
        )

    leaderboard.sort(key=lambda row: row.get("points_ppr", 0.0), reverse=True)
    limited = leaderboard[: max(1, limit)]

    return {
        "week": week,
        "position": position,
        "availability": availability,
        "league_id": league_id,
        "results": limited,
        "total_results": len(leaderboard),
    }


def user_weekly_report(username_or_id: str, season: str, week: int, client: SleeperClient) -> Dict:
    """Return weekly reports for all of a user's leagues for a given season and week."""

    user = client.get_user(username_or_id)
    leagues = list(client.get_user_leagues(user["user_id"], season=season))
    reports: List[Dict[str, Any]] = []
    for league in leagues:
        league_id = league.get("league_id")
        if league_id:
            reports.append(
                {
                    "league": league,
                    "report": summarize_weekly_matchups(str(league_id), week, client),
                }
            )

    return {
        "user": user,
        "season": season,
        "week": week,
        "league_reports": reports,
        "total_leagues": len(leagues),
    }

