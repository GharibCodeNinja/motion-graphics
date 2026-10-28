# output/

Finished videos, one folder per project: `output/<slug>/`.

Each folder holds the final video (`<slug>.mp4`, plus `<slug>-blur.mp4` when a motion-blur version was made and `<slug>--<variant>.mp4` for variants a client asked for), a `poster.jpg`, `delivery.json` (what the delivery is, with the loudness and peak measured on each video file), a human `README.md`, and the supporting documents: the accepted script, the style choice and treatment, the animatic, `SOUND.md` and `CREDITS.txt`, and the project's delivery note. Earlier versions of a changed video move to `previous/` with their date.

The folders are filled by `scripts/publish_output.py`, which runs by itself after every render, every motion-blur render and every sound report, and a new project gets its folder when it is created. The source of a video stays in `projects/<slug>/`.

Videos and images are not committed to git (`.gitignore`), like every other render; the text files are. Folders starting with `_` are test projects and are ignored entirely.
