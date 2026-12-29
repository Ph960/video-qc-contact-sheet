# video-qc-contact-sheet

Tile evenly spaced frames of a video into a single contact-sheet image,
so a whole clip can be quality-checked at a glance — black frames,
frozen sections, framing problems and obvious generation artifacts
show up without scrubbing through the video.

Built for reviewing short AI-generated and edited clips before
publishing: one image per clip, sampled at slice centres so fades and
black head/tail frames do not waste samples.

## Requirements

- Python 3.10+ (standard library only)
- `ffmpeg` and `ffprobe` on PATH

## Usage

```bash
python3 video_qc_contact_sheet.py clip.mp4
# -> clip.contact.jpg (12 frames, near-square grid)

python3 video_qc_contact_sheet.py clip.mp4 -n 20 --cols 5 --width 256 \
    -o sheet.jpg --report sheet.json
```

Options:

| Flag | Default | Meaning |
| --- | --- | --- |
| `-o, --output` | `<input>.contact.jpg` | output image path |
| `-n, --frames` | `12` | number of frames to sample |
| `--cols` | near-square | grid columns |
| `--width` | `320` | thumbnail width in px |
| `--report` | — | also write a JSON report (probe info, grid, timestamps) |

## Example report

```json
{
  "input": "clip.mp4",
  "output": "clip.contact.jpg",
  "video": {"codec": "h264", "width": 720, "height": 1280,
            "fps": 24.0, "duration": 14.0},
  "frames": 12,
  "grid": {"cols": 4, "rows": 3},
  "timestamps": [0.583, 1.75, 2.917]
}
```

## Tests

```bash
python3 -m unittest discover -s tests
```

## License

MIT
