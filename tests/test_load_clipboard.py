"""Exercise clipboard loading through the REPL, without using the system clipboard."""

import asyncio
from unittest.mock import AsyncMock, patch

import chess
import pytest

from chess_cli.base import InitArgs
from chess_cli.game_cmds import GameCmds
from chess_cli.repl import CommandFailure


@pytest.fixture
def cli(tmp_path):
    config = tmp_path / "config.toml"
    config.touch()
    with patch("chess_cli.repl.PromptSession"):
        cli = GameCmds(InitArgs(config_file=str(config)))
    cli.add_new_game()
    cli.game_node = cli.game_node.add_variation(chess.Move.from_uci("e2e4"))
    return cli


def load_clipboard(cli, text):
    with patch("chess_cli.game_cmds.pyperclip.paste", return_value=text):
        asyncio.run(cli.exec_cmd("load -c"))


@pytest.mark.parametrize(
    "text",
    [
        "8/8/8/8/8/8/8/6Xk w - - 0 1",  # unknown piece
        "8/8/8/8/8/8/K6k w - - 0 1",  # missing rank
        "8/8/8/8/8/8/8/K6k x - - 0 1",  # invalid side to move
        "8/8/8/8/8/8/8/K6k w - - -1 1",  # invalid halfmove clock
        "8/8/8/8/8/8/8/8 w - - 0 1",  # parses but is not a valid position
        "  \n",
    ],
)
def test_invalid_clipboard_preserves_games(cli, text, capsys):
    games, node = list(cli.games), cli.game_node
    with pytest.raises(CommandFailure):
        load_clipboard(cli, text)
    assert cli.games == games
    assert cli.game_idx == 1
    assert cli.game_node is node
    assert "Successfully" not in capsys.readouterr().out


@pytest.mark.parametrize("accept", [False, True])
def test_repair_castling_rights_before_adding_game(cli, accept, capsys):
    node = cli.game_node
    cli.yes_no_dialog = AsyncMock(return_value=accept)
    load_clipboard(cli, "8/8/8/8/8/8/8/K6k w K - 0 1")
    cli.yes_no_dialog.assert_awaited_once()
    assert ("Successfully" in capsys.readouterr().out) is accept
    if accept:
        assert len(cli.games) == 3
        assert cli.game_node.board().fen() == "8/8/8/8/8/8/8/K6k w - - 0 1"
    else:
        assert len(cli.games) == 2
        assert cli.game_node is node


def test_valid_fen_appends_game(cli):
    fen = "8/8/8/8/8/8/8/K6k b - - 0 1"
    load_clipboard(cli, f"  {fen}\n")
    assert len(cli.games) == 3
    assert cli.game_node.board().fen() == fen


@pytest.mark.parametrize(
    "pgn",
    [
        "1. e4 e5 1/2-1/2",
        '[Site "https://example.org/games/a/b"]\n\n1. e4 e5 *',
        "{8/8/8/8/8/8/8/K6k} 1. e4 e5 *",
    ],
)
def test_pgn_still_replaces_games(cli, pgn):
    load_clipboard(cli, pgn)
    assert len(cli.games) == 1
    assert cli.game_node.game().end().ply() == 2
