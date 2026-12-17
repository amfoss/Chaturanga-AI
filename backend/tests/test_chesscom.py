import unittest

from backend.app.chess.chesscom import extract_player_games


SAMPLE_PGN = """
[Event "Test"]
[White "ExamplePlayer"]
[Black "Opponent"]
[Date "2026.12.01"]
[Result "*"]
[TimeControl "600"]

1. e4 e5 2. Nf3 Nc6 3. Bb5 a6 *
"""


class ChessComImportTests(unittest.TestCase):
    def test_extracts_only_target_moves(self):
        games = extract_player_games(SAMPLE_PGN, "ExamplePlayer")

        self.assertEqual(len(games), 1)

        moves = [
            p["move"] for p in games[0]["positions"]
        ]

        self.assertEqual(
            moves,
            ["e2e4", "g1f3", "f1b5"],
        )

    def test_ignores_unknown_player(self):
        games = extract_player_games(SAMPLE_PGN, "SomeoneElse")
        self.assertEqual(games, [])

    def test_black_player_moves(self):
        games = extract_player_games(SAMPLE_PGN, "Opponent")

        moves = [
            p["move"] for p in games[0]["positions"]
        ]

        self.assertEqual(
            moves,
            ["e7e5", "b8c6", "a7a6"],
        )


if __name__ == "__main__":
    unittest.main()
