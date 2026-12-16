from __future__ import annotations

import asyncio
from contextlib import closing
from functools import partial, wraps
import pytest
from autocommand import autocommand, autoparse
from autocommand.autoparse import AnnotationError


def _double_int(value):
    return int(value) * 2


def test_pep563_basic_int():
    @autoparse
    def func(arg: int):
        return arg

    assert func(['42']) == 42

    with pytest.raises(SystemExit):
        func(['m'])


def test_pep563_types_and_descriptions(check_help_text):
    @autoparse
    def func(
        note: 'arg_description',  # noqa: F821
        count: (int, 'count_description'),  # noqa: F821
        port: ('port_description', int) = 80,  # noqa: F821
        ratio: float = None,
        flag: bool = False,
    ):
        return note, count, port, ratio, flag

    check_help_text(
        lambda: func(['-h']),
        'arg_description',
        'count_description',
        'port_description',
        reject=(
            "'arg_description'",
            "'count_description'",
            "'port_description'",
        ),
    )

    assert func(['hello', '3', '-p', '8080', '-r', '0.5', '-f']) == (
        'hello',
        3,
        8080,
        0.5,
        True,
    )


def test_pep563_module_globals_and_unannotated():
    @autoparse
    def func(plain, doubled: _double_int):
        return plain, doubled

    assert func(['raw', '6']) == ('raw', 12)
    with pytest.raises(SystemExit):
        func(['raw', 'bad'])

    @autoparse
    def plain_only(arg):
        return arg

    assert plain_only(['raw']) == 'raw'


def test_pep563_bad_annotation():
    with pytest.raises(AnnotationError):
        @autoparse
        def func(arg: 1000):
            return arg


def test_pep563_wrapped_function():
    def passthrough(fn):
        @wraps(fn)
        def wrapper(*args, **kwargs):
            return fn(*args, **kwargs)

        return wrapper

    @autoparse
    @passthrough
    def func(arg: int) -> NonExistentReturnType:  # noqa: F821
        return arg

    assert func(['7']) == 7
    with pytest.raises(SystemExit):
        func(['bad'])


def test_pep563_partial_and_callable_instance():
    def base(prefix: str, count: int):
        return prefix, count

    partial_func = autoparse(partial(base, 'hi'))
    assert partial_func(['5']) == ('hi', 5)
    with pytest.raises(SystemExit):
        partial_func(['bad'])

    class Runner:
        def __call__(self, prefix: str, count: int):
            return prefix, count

    callable_func = autoparse(Runner())
    assert callable_func(['go', '9']) == ('go', 9)
    with pytest.raises(SystemExit):
        callable_func(['go', 'bad'])

    partial_callable = autoparse(partial(Runner(), 'go'))
    assert partial_callable(['9']) == ('go', 9)
    with pytest.raises(SystemExit):
        partial_callable(['bad'])


def test_pep563_autocommand_async():
    with closing(asyncio.new_event_loop()) as loop:
        @autocommand(False, loop=loop, pass_loop=True)
        async def main(loop, count: int):
            return count

        assert main(['12']) == 12
        with pytest.raises(SystemExit):
            main(['bad'])
