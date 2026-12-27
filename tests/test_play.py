"""Move entry through the prompt and the play command."""

import asyncio

import pytest
from prompt_toolkit.application import create_app_session
from prompt_toolkit.input import DummyInput
from prompt_toolkit.output import DummyOutput

from chess_cli.base import InitArgs
from chess_cli.fast_move_input import FastMoveInput
from chess_cli.game_cmds import GameCmds


class MoveCli(GameCmds, FastMoveInput):
    pass


@pytest.fixture
def cli(tmp_path):
    config = tmp_path / "config.toml"
    config.touch()
    with create_app_session(input=DummyInput(), output=DummyOutput()):
        return MoveCli(InitArgs(config_file=str(config)))


@pytest.mark.parametrize(
    ("commands", "expected"),
    [
        (["nf3", "nf6"], "g1f3 g8f6"),
        (["play nf3 nf6"], "g1f3 g8f6"),
        (["pl d4 d5 Nf3 nf6 nbd2"], "d2d4 d7d5 g1f3 g8f6 b1d2"),
        (["play e4 e5 nf3 nc6 bc4 nf6 o-o"], "e2e4 e7e5 g1f3 b8c6 f1c4 g8f6 e1g1"),
        # Both the b-pawn and the bishop on d2 can capture on c3.
        (["play d3 e5 Bd2 Bb4 e3 Bc3 bxc3"], "d2d3 e7e5 c1d2 f8b4 e2e3 b4c3 b2c3"),
        (["play b1c3 b8c6"], "b1c3 b8c6"),
    ],
)
def test_move_input(cli, commands, expected):
    for command in commands:
        asyncio.run(cli.exec_cmd(command))
    assert [move.uci() for move in cli.game_node.board().move_stack] == expected.split()


def test_play_stops_at_illegal_move(cli, capsys):
    asyncio.run(cli.exec_cmd("play nf3 nf3 d5"))
    assert "Error: Illegal move: nf3" in capsys.readouterr().out
    assert [move.uci() for move in cli.game_node.board().move_stack] == ["g1f3"]
