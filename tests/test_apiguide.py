"""The reference for agents: nothing in a finished area is left without words, and the file follows the code."""

import pytest

from lab import apiguide


@pytest.fixture(scope="module")
def spec():
    return apiguide.schema()


def test_every_address_and_field_of_a_finished_area_has_words(spec):
    assert apiguide.missing(spec) == []


def test_every_address_is_in_one_area_or_named_as_not_described(spec):
    listed = [a for _, _, rows in apiguide.AREAS for a in rows]
    assert len(listed) == len(set(listed))
    text = apiguide.document(spec)
    for path, row in spec["paths"].items():
        for method in row:
            assert text.count(f"`{method.upper()} {path}`\n") == 1, path


def test_a_field_without_words_is_found():
    form = dict(properties=dict(a=dict(type="string"), b={"$ref": "#/components/schemas/Inner"}))
    inner = dict(properties=dict(c=dict(type="integer", description="A number.")))
    body = dict(content={"application/json": dict(schema={"$ref": "#/components/schemas/Outer"})})
    path = dict(post=dict(summary="Add", description="Adds.", requestBody=body, parameters=[dict(name="ident")]))
    made = dict(paths={a.split(" ")[1]: dict.fromkeys(("get", "post", "put", "patch", "delete"), path["post"]) for _, _, rows in apiguide.AREAS for a in rows},
                components=dict(schemas=dict(Outer=form, Inner=inner)))  # fmt: skip
    found = apiguide.missing(made)
    assert "Outer.a has no description" in found and "Outer.b has no description" in found
    assert not any("Inner.c" in f for f in found) and any("ident has no description" in f for f in found)


def test_the_documentation_file_is_up_to_date(spec):
    assert apiguide.FILE.read_text("utf8") == apiguide.document(spec), "Run ./start.sh manual"


def test_the_guide_to_writing_a_script_is_up_to_date():
    """It is generated from the code it describes, so it is only worth having if it matches.

    The first draft of it invented a `::result::` line the runner does not look for. Generating
    the parts that can drift, and checking the file against the generator, is what stops the next
    one doing the same.
    """
    from lab import scriptguide

    assert scriptguide.FILE.read_text("utf8") == scriptguide.document(), "Run ./start.sh manual"
