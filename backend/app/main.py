from fastapi import FastAPI, HTTPException
from pydantic import BaseModel

from app.chess.chesscom import (
    download_month,
    extract_player_games,
)

app = FastAPI(title="Chaturanga AI")


class ChessComImportRequest(BaseModel):
    username: str
    year: int
    month: int


@app.post("/api/players/import")
def import_player_games(request: ChessComImportRequest):
    try:
        pgn_text = download_month(
            request.username,
            request.year,
            request.month,
        )

        games = extract_player_games(
            pgn_text,
            request.username,
        )

    except (ValueError, RuntimeError) as error:
        raise HTTPException(
            status_code=400,
            detail=str(error),
        ) from error

    return {
        "username": request.username,
        "games_imported": len(games),
        "positions_extracted": sum(
            len(game["positions"]) for game in games
        ),
    }