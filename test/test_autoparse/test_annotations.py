import pytest
from autocommand.autoparse import AnnotationError

try:
    from typing import Annotated
except ImportError:
    Annotated = None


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


@pytest.mark.skipif(
    Annotated is None,
    reason='typing.Annotated is unavailable on this Python version')
def test_annotated_annotation_types(check_parse, check_help_text):
    def factory(value):
        return "FACTORY({})".format(value)

    def func(
        typed_arg: Annotated[int, "typed_arg description"],
        factory_arg: Annotated[str, factory],
        note_factory: Annotated[str, "factory description", factory],
        tuple_metadata: Annotated[str, (factory, "tuple description")]):
        pass

    check_help_text(
        lambda: check_parse(func, '-h'),
        "typed_arg description",
        "factory description",
        "tuple description")

    check_parse(
        func,
        "1", "2", "3", "4",
        typed_arg=1,
        factory_arg="FACTORY(2)",
        note_factory="FACTORY(3)",
        tuple_metadata="FACTORY(4)")


@pytest.mark.skipif(
    Annotated is None,
    reason='typing.Annotated is unavailable on this Python version')
def test_bad_annotated_metadata(check_parse):
    def check_bad(annotation):
        def func(arg: annotation):
            pass

        with pytest.raises(AnnotationError):
            check_parse(func)

    check_bad(Annotated[int, object()])
    check_bad(Annotated[int, "first description", "second description"])
    check_bad(Annotated[int, int, float])
    check_bad(Annotated[int, (int, "first"), (float, "second")])
