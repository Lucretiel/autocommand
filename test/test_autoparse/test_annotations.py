import pytest
from autocommand.autoparse import AnnotationError

try:
    from typing import Annotated
except ImportError:
    Annotated = None


skip_without_annotated = pytest.mark.skipif(
    Annotated is None,
    reason='typing.Annotated unavailable')


@pytest.mark.parametrize("type_object", [
    int,
    lambda value: "FACTORY({})".format(value)
])
def test_all_annotation_types(check_parse, check_help_text, type_object):
    #  type_object is either `int` or a factory function that converts "str" to
    #  "FACTORY(str)"
    def func(
        typed_arg: type_object,
        note_arg: "note_arg description",
        note_type: ("note_type description", type_object),
        type_note: (type_object, "type_note description")): pass

    check_help_text(
        lambda: check_parse(func, '-h'),
        "note_arg description",
        "note_type description",
        "type_note description")

    check_parse(
        func,
        "1", "2", "3", "4",
        typed_arg=type_object("1"),
        note_arg="2",
        note_type=type_object("3"),
        type_note=type_object("4"))


@skip_without_annotated
def test_annotated_parser_metadata(check_parse):
    def factory(value):
        return "FACTORY({})".format(value)

    def func(arg: Annotated[str, factory]): pass

    check_parse(func, "value", arg="FACTORY(value)")


@skip_without_annotated
def test_annotated_parser_and_description_metadata(
        check_parse, check_help_text):
    def factory(value):
        return "FACTORY({})".format(value)

    def func(
        separate: Annotated[str, factory, "separate description"],
        tupled: Annotated[str, (factory, "tupled description")],
        typed: Annotated[int, "typed description"]): pass

    check_help_text(
        lambda: check_parse(func, '-h'),
        "separate description",
        "tupled description",
        "typed description")

    check_parse(
        func,
        "1", "2", "3",
        separate="FACTORY(1)",
        tupled="FACTORY(2)",
        typed=3)


@skip_without_annotated
def test_annotated_ignores_unknown_metadata(check_parse):
    marker = object()

    def func(arg: Annotated[int, marker]): pass

    check_parse(func, "5", arg=5)


@skip_without_annotated
def test_annotated_rejects_multiple_parser_metadata(check_parse):
    def func(arg: Annotated[str, int, float]): pass

    with pytest.raises(AnnotationError):
        check_parse(func)


@pytest.mark.parametrize('bad_annotation', [
    1000,  # An int? What?
    {'foo': 'bar'},  # A dict isn't any better
    [int, 'fooo'],  # For implementation ease we do ask for a tuple
    (),  # Though the tuple should have things in it
    (int,),  # More things
    (int, 'hello', 'world'),  # TOO MANY THINGS
    (int, int),  # The wrong kinds of things
    ("hello", "world"),  # Nope this is bad too
    (lambda value: value, lambda value: value),  # Too many lambdas
])
def test_bad_annotation(bad_annotation, check_parse):
    def func(arg: bad_annotation): pass

    with pytest.raises(AnnotationError):
        check_parse(func)
