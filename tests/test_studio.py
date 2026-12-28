"""Fast unit tests (no models, no rendering). Run: .venv/bin/python -m pytest -q"""
import numpy as np, pytest
from studio import music, qa, sfx
from studio.align import _fill, _match
from studio.assemble import captions, ts
from studio.timeline import CueError, make_resolver

W = [[w, i * .5, i * .5 + .4, "n1"] for i, w in enumerate("Gold left London. Then more gold crossed the ocean.".split())]


def test_cues():
    c = make_resolver(W, {"n1": 0.0}, 10.0)
    assert c("gold") == 0 and c("gold ~2") == 2.5 and c("left london +0.25") == .75 and c("#n1 +1") == 1 and c("end -1") == 9 and c(3) == 3


def test_unspoken_cue_is_an_error():
    with pytest.raises(CueError):
        make_resolver(W, {}, 10)("silver")


def test_alignment_survives_numerals():
    heard = [("In", 0, .2), ("1906,", .3, 1.2), ("gold", 1.3, 1.6)]
    t, _ = _match("In nineteen oh six gold".split(), heard)
    t = _fill(t, 2.0)
    assert all(a[1] <= b[0] + 1e-6 for a, b in zip(t, t[1:])) and t[-1] == [1.3, 1.6]


def test_captions_complete_and_ordered():
    tl = {"duration": 10, "scenes": [{"start": 0, "words": W}]}
    cs = captions(tl)
    assert " ".join(t.replace("\n", " ") for *_, t in cs) == " ".join(w[0] for w in W)
    assert all(a[1] <= b[0] for a, b in zip(cs, cs[1:]))
    assert ts(3661.5) == "01:01:01,500"


def test_numbers_compare_equal_spoken_or_written():
    assert qa.spoken("In 1907, $235 million") == qa.spoken("in nineteen oh seven two hundred and thirty-five million dollars".replace("oh ", ""))
    assert qa.wer("a b c".split(), "a x c".split()) == pytest.approx(1 / 3)


def test_music_fits_cue_length_and_is_deterministic():
    for m in music.MOODS:
        ev = music.compose(m, 30, 1)
        assert ev == music.compose(m, 30, 1)
        assert max(e[1] for e in ev) < 30 and all(0 < e[3] < 128 and 0 < e[4] < 128 for e in ev)


def test_sfx_are_finite():
    for k in sfx.LIB:
        x = sfx.get(k)
        assert np.isfinite(x).all() and 0.5 < np.abs(x).max() <= 1.0


def test_publishing_is_off_by_default():
    from studio.config import Production
    from studio.publish import blockers
    p = Production.load("_demo")
    b = blockers(p, p.out / "nope.mp4")
    assert any("disabled" in x for x in b) and any("approval" in x for x in b)


def test_recorded_crop_applies_unless_the_shot_overrides_it(tmp_path):
    """Stereo cards once went on screen with both halves showing because the asset's crop was ignored."""
    import json
    from types import SimpleNamespace
    from studio import timeline
    (tmp_path / "audio/narration").mkdir(parents=True); (tmp_path / "p.jpg").write_bytes(b"x")
    (tmp_path / "audio/narration/timing.json").write_text(json.dumps({"n1": {"dur": 4, "words": [["Gold", 0, .4]]}}))
    man = {"p": {"path": "p.jpg", "sha256": "0", "crop": [.1, .1, .5, .9], "credit": "Archive"}}
    shots = [{"type": "photo", "asset": "p"}, {"at": 2, "type": "photo", "asset": "p", "crop": [0, 0, 1, 1], "credit": "Archive, 1908"}]
    prod = SimpleNamespace(dir=tmp_path, build=tmp_path / "build", slug="t", fps=24, size=[1920, 1080], channel={}, manifest=lambda: man,
                           segments=lambda: [{"id": "n1", "text": "Gold"}], storyboard=lambda: {"scenes": [{"id": "s1", "segs": ["n1"], "shots": shots}]})
    tl, jobs = timeline.build(prod)
    assert [j[5]["crop"] for j in jobs] == [[.1, .1, .5, .9], [0, 0, 1, 1]]
    assert [s["credit"] for s in tl["scenes"][0]["shots"]] == ["Archive", "Archive, 1908"]


def test_captions_keep_initials_and_pace():
    from studio.assemble import captions
    words = "It had a seventy-year-old man named J. P. Morgan.".split()
    ws = [[w, i * .35, i * .35 + .3, "f7"] for i, w in enumerate(words)]
    cs = captions({"duration": 8, "scenes": [{"start": 0, "words": ws}]})
    assert len(cs) == 1 and "J. P. Morgan" in cs[0][2].replace("\n", " ")


def test_package_fingerprint_changes_with_metadata(tmp_path):
    from types import SimpleNamespace
    from studio.package import fingerprint
    (tmp_path / "metadata.yaml").write_text("title: A")
    prod, tl = SimpleNamespace(dir=tmp_path, manifest=lambda: {}), {"scenes": [{"start": 0, "chapter": "x", "shots": []}]}
    a = fingerprint(prod, tl); (tmp_path / "metadata.yaml").write_text("title: B")
    assert a != fingerprint(prod, tl)


def test_dossier_without_a_script_title(tmp_path):
    from types import SimpleNamespace
    from studio.package import dossier
    (tmp_path / "script.yaml").write_text("segments: [{id: a, text: Hello., no_claims: true}]")
    dossier(SimpleNamespace(dir=tmp_path, out=tmp_path, slug="untitled"), {"scenes": [{"start": 0, "segs": ["a"], "shots": []}]})
    assert "Hello." in (tmp_path / "script.md").read_text()


def test_captions_use_the_pause_before_a_fast_line_and_wrap_evenly():
    slow = [[w, i * .6, i * .6 + .5, "a"] for i, w in enumerate("One tap was being turned off.".split())]
    fast = [[w, 5 + i * .24, 5 + i * .24 + .2, "b"] for i, w in enumerate("Borrowers would have to find money elsewhere.".split())]
    after = [[w, 6.72 + i * .4, 6.72 + i * .4 + .3, "c"] for i, w in enumerate("It was already very scarce there.".split())]
    cs = captions({"duration": 20, "scenes": [{"start": 0, "words": slow + fast + after}]})
    assert 4.55 <= cs[1][0] < 4.9 and cs[0][1] <= cs[1][0]
    long = "So if both ever happened on the same morning, a great deal of money would depend".split()
    cs = captions({"duration": 20, "scenes": [{"start": 0, "words": [[w, i * .3, i * .3 + .2, "c"] for i, w in enumerate(long)]}]})
    assert all(len(l) <= 44 for *_, t in cs for l in t.split("\n"))


def test_shorts_drop_wide_screen_labels_without_touching_the_film():
    from studio.shorts import plain
    tl = {"fps": 24, "scenes": [{"id": "s1", "overlays": [{"type": "slug"}], "shots": [{"type": "photo", "credit": "LoC"}]}, {"id": "s2", "overlays": [], "shots": []}]}
    p = plain(tl, {"s1"})
    assert [x["id"] for x in p["scenes"]] == ["s1"] and p["scenes"][0]["overlays"] == [] and p["scenes"][0]["shots"][0]["credit"] == ""
    assert tl["scenes"][0]["overlays"] and tl["scenes"][0]["shots"][0]["credit"] == "LoC"
