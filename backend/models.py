
from sqlalchemy import ForeignKey, Integer, String, Text
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column, relationship


class Base(DeclarativeBase):
    pass


class Player(Base):
    __tablename__ = "players"

    id: Mapped[int] = mapped_column(primary_key=True)
    username: Mapped[str] = mapped_column(String(100), unique=True, nullable=False)

    games: Mapped[list["Game"]] = relationship(
        back_populates="player",
        cascade="all, delete-orphan",
    )


class Game(Base):
    __tablename__ = "games"

    id: Mapped[int] = mapped_column(primary_key=True)
    player_id: Mapped[int] = mapped_column(ForeignKey("players.id"))

    date: Mapped[str] = mapped_column(String(20))
    time: Mapped[str] = mapped_column(String(20))
    time_control: Mapped[str | None] = mapped_column(String(50))
    player_color: Mapped[str] = mapped_column(String(5))
    player_rating: Mapped[str | None] = mapped_column(String(20))
    opponent_rating: Mapped[str | None] = mapped_column(String(20))
    result: Mapped[str | None] = mapped_column(String(10))

    player: Mapped["Player"] = relationship(back_populates="games")
    positions: Mapped[list["Position"]] = relationship(
        back_populates="game",
        cascade="all, delete-orphan",
    )


class Position(Base):
    __tablename__ = "positions"

    id: Mapped[int] = mapped_column(primary_key=True)
    game_id: Mapped[int] = mapped_column(ForeignKey("games.id"))
    ply: Mapped[int] = mapped_column(Integer)
    fen: Mapped[str] = mapped_column(Text)
    move: Mapped[str] = mapped_column(String(5))
    after_fen: Mapped[str] = mapped_column(Text)

    game: Mapped["Game"] = relationship(back_populates="positions")
