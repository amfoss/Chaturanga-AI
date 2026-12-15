"""Import historical Chess.com games for Chaturanga AI."""

import io
from urllib.error import HTTPError, URLError
from urllib.parse import quote
from urllib.request import Request, urlopen

import chess
import chess.pgn


USER_AGENT = "ChaturangaAI/0.1 (educational chess project)"


def download_month(username: str, year: int, month: int) -> str:
    """Download a month's PGN archive from Chess.com's public API."""
    username = username.strip()

    if not username or not 1 <= month <= 12 or not 2000 <= year <= 2100:
        raise ValueError("Invalid username, year, or month")

    url = (
        f"https://api.chess.com/pub/player/"
        f"{quote(username, safe='')}/games/{year}/{month:02d}/pgn"
    )

    request = Request(url, headers={"User-Agent": USER_AGENT})

    try:
        with urlopen(request, timeout=30) as response:
            return response.read().decode("utf-8-sig")
    except (HTTPError, URLError, TimeoutError) as exc:
        raise RuntimeError(
            f"Could not download Chess.com archive: {exc}"
        ) from exc


def extract_player_games(pgn_text: str, username: str) -> list[dict]:
    """Extract only the target player's decisions from PGN games."""
    username = username.strip().casefold()
    source = io.StringIO(pgn_text)
    games = []

    while (game := chess.pgn.read_game(source)) is not None:
        if game.errors:
            continue

        white = game.headers.get("White", "").casefold()
        black = game.headers.get("Black", "").casefold()

        if username not in (white, black):
            continue

        player_color = chess.WHITE if white == username else chess.BLACK
        board = game.board()
        positions = []

        for ply, move in enumerate(game.mainline_moves(), start=1):
            fen_before = board.fen()
            is_player_turn = board.turn == player_color

            board.push(move)

            if is_player_turn:
                positions.append({
                    "ply": ply,
                    "fen": fen_before,
                    "move": move.uci(),
                    "after_fen": board.fen(),
                })

        games.append({
            "date": game.headers.get(
                "UTCDate", game.headers.get("Date", "")
            ),
            "time": game.headers.get("UTCTime", "00:00:00"),
            "time_control": game.headers.get("TimeControl"),
            "player_color": "white" if player_color else "black",
            "player_rating": game.headers.get(
                "WhiteElo" if player_color else "BlackElo"
            ),
            "opponent_rating": game.headers.get(
                "BlackElo" if player_color else "WhiteElo"
            ),
            "result": game.headers.get("Result"),
            "positions": positions,
        })

    games.sort(key=lambda g: (g["date"], g["time"]))
    return games