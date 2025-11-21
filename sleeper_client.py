from __future__ import annotations

from typing import Any, Dict, Iterable, Mapping, Optional

import httpx

BASE_URL = "https://api.sleeper.app/v1"
SPORT = "nfl"


class SleeperClient:
    """Thin wrapper around the Sleeper public API."""

    def __init__(self, base_url: str = BASE_URL, timeout: float = 15.0) -> None:
        self._client = httpx.Client(base_url=base_url, timeout=timeout)

    def __enter__(self) -> "SleeperClient":
        return self

    def __exit__(self, exc_type, exc_val, exc_tb) -> None:  # type: ignore[override]
        self.close()

    def close(self) -> None:
        self._client.close()

    def _get(self, path: str, params: Optional[Dict[str, Any]] = None) -> Any:
        response = self._client.get(path, params=params)
        response.raise_for_status()
        return response.json()

    def get_user(self, username_or_id: str) -> Dict[str, Any]:
        """Fetch a user by username or id."""

        return self._get(f"/user/{username_or_id}")

    def get_league(self, league_id: str) -> Dict[str, Any]:
        return self._get(f"/league/{league_id}")

    def get_league_users(self, league_id: str) -> Iterable[Dict[str, Any]]:
        return self._get(f"/league/{league_id}/users")

    def get_league_rosters(self, league_id: str) -> Iterable[Dict[str, Any]]:
        return self._get(f"/league/{league_id}/rosters")

    def get_matchups(self, league_id: str, week: int) -> Iterable[Dict[str, Any]]:
        return self._get(f"/league/{league_id}/matchups/{week}")

    def get_user_leagues(self, user_id: str, season: str, sport: str = SPORT) -> Iterable[Dict[str, Any]]:
        return self._get(f"/user/{user_id}/leagues/{sport}/{season}")

    def get_players(self, sport: str = SPORT) -> Mapping[str, Dict[str, Any]]:
        return self._get(f"/players/{sport}")

    def get_weekly_stats(self, week: int, sport: str = SPORT, season_type: str = "regular") -> Iterable[Dict[str, Any]]:
        return self._get(f"/stats/{sport}/{season_type}/{week}")

