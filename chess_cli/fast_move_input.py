import re
from contextlib import suppress
from typing import override

import chess

from .base import Base, InitArgs

# Normal SAN regex but allowing the piece to be lower case as well.
SAN_REGEX = re.compile(
    r"^([nbkrqNBKRQ])?([a-h])?([1-8])?[\-x]?([a-h][1-8])(=?[nbrqkNBRQK])?[\+#]?\Z"
)
CASTLE_REGEX = re.compile(r"[Oo0]-?[Oo0](-?[Oo0])?")


def parse_move(board: chess.Board, text: str) -> chess.Move:
    """Parse SAN with the same lowercase shortcuts for direct input and play."""
    if match := SAN_REGEX.fullmatch(text):
        piece = match[1]
        if piece == "b" and not match[2]:
            # Prefer a legal move from the b-file over a lowercase bishop.
            with suppress(ValueError):
                return board.parse_san(text)
        if piece:
            text = piece.upper() + text[1:]
    elif match := CASTLE_REGEX.fullmatch(text):
        text = "O-O-O" if match[1] else "O-O"
    return board.parse_san(text)


class FastMoveInput(Base):
    """An extention to chess-cli to be able to type moves directly, without the play command."""

    def __init__(self, args: InitArgs) -> None:
        super().__init__(args)
        for cmd in self._cmds:
            assert not SAN_REGEX.fullmatch(cmd) and not CASTLE_REGEX.fullmatch(
                cmd
            ), f"The command {cmd} could be a SAN move."

    @override
    async def exec_cmd(self, prompt: str) -> None:
        prompt = prompt.strip()
        if not SAN_REGEX.fullmatch(prompt) and not CASTLE_REGEX.fullmatch(prompt):
            await super().exec_cmd(prompt)
            return
        try:
            move = parse_move(self.game_node.board(), prompt)
        except (chess.IllegalMoveError, chess.AmbiguousMoveError) as e:
            self.perror(f"Invalid move {prompt}: {e}")
            return
        self.game_node = self.game_node.add_variation(move)
