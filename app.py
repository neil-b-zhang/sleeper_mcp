from __future__ import annotations

from typing import Any, Dict, Optional

import httpx
from fastapi import FastAPI, HTTPException

from reports import summarize_weekly_matchups, top_weekly_players, user_weekly_report
from sleeper_client import SleeperClient

app = FastAPI(
    title="Sleeper MCP",
    description="A lightweight bridge between the Sleeper API and ChatGPT via MCP.",
    version="0.1.0",
)


def _client() -> SleeperClient:
    return SleeperClient()


@app.get("/health")
def health() -> Dict[str, str]:
    return {"status": "ok"}


@app.get("/api/users/{username}")
def get_user(username: str) -> Dict[str, Any]:
    try:
        with _client() as client:
            return client.get_user(username)
    except httpx.HTTPStatusError as exc:
        raise HTTPException(status_code=exc.response.status_code, detail=exc.response.text)


@app.get("/api/leagues/{league_id}")
def get_league(league_id: str) -> Dict[str, Any]:
    try:
        with _client() as client:
            return client.get_league(league_id)
    except httpx.HTTPStatusError as exc:
        raise HTTPException(status_code=exc.response.status_code, detail=exc.response.text)


@app.get("/api/leagues/{league_id}/rosters")
def league_rosters(league_id: str) -> Dict[str, Any]:
    try:
        with _client() as client:
            rosters = list(client.get_league_rosters(league_id))
            return {"league_id": league_id, "rosters": rosters}
    except httpx.HTTPStatusError as exc:
        raise HTTPException(status_code=exc.response.status_code, detail=exc.response.text)


@app.get("/api/leagues/{league_id}/users")
def league_users(league_id: str) -> Dict[str, Any]:
    try:
        with _client() as client:
            users = list(client.get_league_users(league_id))
            return {"league_id": league_id, "users": users}
    except httpx.HTTPStatusError as exc:
        raise HTTPException(status_code=exc.response.status_code, detail=exc.response.text)


@app.get("/api/leagues/{league_id}/matchups/{week}")
def league_matchups(league_id: str, week: int) -> Dict[str, Any]:
    try:
        with _client() as client:
            matchups = list(client.get_matchups(league_id, week))
            return {"league_id": league_id, "week": week, "matchups": matchups}
    except httpx.HTTPStatusError as exc:
        raise HTTPException(status_code=exc.response.status_code, detail=exc.response.text)


@app.get("/api/leagues/{league_id}/weekly-report/{week}")
def weekly_report(league_id: str, week: int) -> Dict[str, Any]:
    try:
        with _client() as client:
            return summarize_weekly_matchups(league_id, week, client)
    except httpx.HTTPStatusError as exc:
        raise HTTPException(status_code=exc.response.status_code, detail=exc.response.text)


@app.get("/api/leagues/{league_id}/top-players/{week}")
def weekly_top_players(
    league_id: str,
    week: int,
    position: Optional[str] = None,
    availability: str = "all",
    limit: int = 25,
) -> Dict[str, Any]:
    """Return top scorers for a given week with optional filters."""

    try:
        with _client() as client:
            return top_weekly_players(
                week=week,
                client=client,
                league_id=league_id,
                position=position,
                availability=availability,
                limit=limit,
            )
    except httpx.HTTPStatusError as exc:
        raise HTTPException(status_code=exc.response.status_code, detail=exc.response.text)


@app.get("/api/users/{username}/leagues/{season}")
def user_leagues(username: str, season: str) -> Dict[str, Any]:
    try:
        with _client() as client:
            user = client.get_user(username)
            leagues = list(client.get_user_leagues(user["user_id"], season=season))
            return {"user": user, "season": season, "leagues": leagues}
    except httpx.HTTPStatusError as exc:
        raise HTTPException(status_code=exc.response.status_code, detail=exc.response.text)


@app.get("/api/users/{username}/weekly-report/{season}/{week}")
def user_report(username: str, season: str, week: int) -> Dict[str, Any]:
    try:
        with _client() as client:
            return user_weekly_report(username, season, week, client)
    except httpx.HTTPStatusError as exc:
        raise HTTPException(status_code=exc.response.status_code, detail=exc.response.text)

