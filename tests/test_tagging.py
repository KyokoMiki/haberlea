import shutil
import subprocess
from pathlib import Path

import pytest
from mutagen.flac import FLAC
from mutagen.mp4 import MP4
from mutagen.oggopus import OggOpus
from mutagen.oggvorbis import OggVorbis

from haberlea.tagging import TaggingContext, tag_file
from haberlea.utils.models import (
    CodecEnum,
    ContainerEnum,
    CreditsInfo,
    Tags,
    TrackInfo,
)

pytestmark = pytest.mark.skipif(shutil.which("ffmpeg") is None, reason="needs ffmpeg")

READERS = {
    ContainerEnum.m4a: ("alac", lambda path: MP4(path)["\xa9wrt"]),
    ContainerEnum.flac: ("flac", lambda path: FLAC(path)["composer"]),
    ContainerEnum.ogg: ("libvorbis", lambda path: OggVorbis(path)["composer"]),
    ContainerEnum.opus: ("libopus", lambda path: OggOpus(path)["composer"]),
}


def tag(
    tmp_path: Path,
    container: ContainerEnum,
    name: str,
    composer: str | None,
    credits_list: list[CreditsInfo],
) -> Path:
    path = tmp_path / f"{name}.{container.name}"
    subprocess.run(
        ["ffmpeg", "-loglevel", "error", "-f", "lavfi", "-i", "sine=duration=0.1"]
        + ["-c:a", READERS[container][0], str(path)],
        check=True,
    )
    track = TrackInfo(
        name="T",
        album="A",
        album_id="1",
        artists=["B"],
        release_year=2023,
        codec=CodecEnum.FLAC,
        tags=Tags(composer=composer),
        cover_url="",
    )
    tag_file(TaggingContext(path, None, track, credits_list, "", container))
    return path


@pytest.mark.parametrize("container", list(READERS))
def test_composer_is_written(tmp_path: Path, container: ContainerEnum) -> None:
    path = tag(tmp_path, container, "one", "C & D", [])

    assert READERS[container][1](path) == ["C & D"]


def test_composer_credit_does_not_move_the_next_composer_tag(tmp_path: Path) -> None:
    tag(tmp_path, ContainerEnum.m4a, "one", "C", [CreditsInfo("composer", ["E"])])
    path = tag(tmp_path, ContainerEnum.m4a, "two", "D", [])

    assert MP4(path)["\xa9wrt"] == ["D"]


def test_missing_composer_is_not_written(tmp_path: Path) -> None:
    path = tag(tmp_path, ContainerEnum.m4a, "one", None, [])

    assert "\xa9wrt" not in MP4(path)
