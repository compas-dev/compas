"""Verify annotation group visibility, serialization, and membership constraints."""

import json
from dataclasses import replace
from uuid import uuid4

import pytest

from compas.scene import AnnotationGroup
from compas.scene import Scene
from compas.scene import TextAnnotation


def test_groups_round_trip_and_preserve_member_visibility():
    scene = Scene()
    first = scene.add_annotation(TextAnnotation("First", (0, 0, 0)))
    second = scene.add_annotation(TextAnnotation("Second", (1, 0, 0)), show=False)
    other = scene.add_annotation(TextAnnotation("Other", (2, 0, 0)))
    group = scene.add_annotation_group("Section A–A", (first.guid, second.guid), show=False)

    assert scene.visible_annotations == (other,)
    restored = Scene.from_jsonstring(scene.to_jsonstring())
    assert restored.annotation_groups == (group,)
    assert [entry.guid for entry in restored.visible_annotations] == [other.guid]

    restored.annotation_groups = (replace(group, show=True),)
    assert [entry.guid for entry in restored.visible_annotations] == [first.guid, other.guid]
    assert not restored.annotation(second.guid).show
    restored.remove_annotation(first.guid)
    assert restored.annotation_groups == (replace(group, members=(second.guid,), show=True),)
    restored.clear(clear_context=False)
    assert restored.annotations == restored.annotation_groups == ()


def test_group_updates_validate_membership_atomically():
    scene = Scene()
    entry = scene.add_annotation(TextAnnotation("Note", (0, 0, 0)))
    group = scene.add_annotation_group("Notes", (entry.guid,))

    with pytest.raises(ValueError, match="multiple groups"):
        scene.annotation_groups = (group, AnnotationGroup("Other", (entry.guid,)))
    with pytest.raises(ValueError, match="does not belong"):
        scene.annotation_groups = (replace(group, members=(uuid4(),)),)
    with pytest.raises(ValueError, match="Duplicate scene element GUID"):
        scene.annotation_groups = (replace(group, guid=entry.guid),)
    assert scene.annotation_groups == (group,)


def test_v7_scene_reopens_with_ungrouped_annotations():
    scene = Scene()
    entry = scene.add_annotation(TextAnnotation("Survey", (0, 0, 0)))
    envelope = json.loads(scene.to_jsonstring())
    data = envelope["data"]
    del data["annotation_groups"]
    data["version"] = 7
    data["annotations"][0]["data"]["version"] = 3
    del data["annotations"][0]["data"]["color"]

    restored = Scene.from_jsonstring(json.dumps(envelope))
    assert restored.annotation_groups == ()
    assert [annotation.guid for annotation in restored.visible_annotations] == [entry.guid]
