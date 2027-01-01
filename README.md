# video-frames-templates

Reusable animated frames for videos rendered in Python with Pillow and FFmpeg.
Each asset draws itself for any time `t`, at 1080p or 4K.

## Assets

### For any video

| Asset | Use it for | Preview |
| --- | --- | --- |
| [**title**](src/video_frames/title/template.py) | Headings and plain text cards | <img src="assets/title/preview.png" width="320" alt="Title with accent line and subtitle"> |
| [**card**](src/video_frames/card/template.py) | Points and lessons, alone or in a row | <img src="assets/card/preview.png" width="320" alt="Three cards, one highlighted"> |
| [**diagram**](src/video_frames/diagram/template.py) | Boxes joined by growing dotted lines; workflow states such as running and failed | <img src="assets/diagram/preview.png" width="320" alt="Servers connected to a registry"> |
| [**steps**](src/video_frames/steps/template.py) | Stages that light up in turn, across or down; one can fail | <img src="assets/steps/preview.png" width="320" alt="Five pipeline stages"> |
| [**terminal**](src/video_frames/terminal/template.py) | Typed commands and their output | <img src="assets/terminal/preview.png" width="320" alt="Terminal window"> |
| [**code**](src/video_frames/code/template.py) | Code that types itself, with line focus and edits | <img src="assets/code/preview.png" width="320" alt="Editor window with a highlighted change"> |
| [**table**](src/video_frames/table/template.py) | Query results, dataframes, data being cleaned | <img src="assets/table/preview.png" width="320" alt="Table with a corrected cell and a missing value"> |
| [**chart**](src/video_frames/chart/template.py) | Bars, lines, scatter plots and meters | <img src="assets/chart/preview.png" width="320" alt="Training and validation loss"> |
| [**nested**](src/video_frames/nested/template.py) | Boxes inside boxes, with a camera that zooms in and out | <img src="assets/nested/preview.png" width="320" alt="Five boxes inside each other, from AI to agents"> |
| [**chat**](src/video_frames/chat/template.py) | Questions to an AI assistant that type themselves, and answers that stream in; the input strip alone | <img src="assets/chat/preview.png" width="320" alt="Chat with two questions and two answers"> |
| [**icons**](src/video_frames/shared/icons.py) | 29 icons, for any asset or as transparent PNGs | <img src="assets/icons/preview.png" width="320" alt="All icons with their names"> |

### The cutting mat

A complete look for a series: everything is a piece of paper on a green cutting mat, and what
belongs together is tied with red string. It has its own chats, tables, networks, intro, outro
and thumbnails. See [Use the cutting mat](#use-the-cutting-mat).

| Asset | Use it for | Preview |
| --- | --- | --- |
| [**cuttingmat**](src/video_frames/cuttingmat/stage.py) | Paper that drops, slides and gets swept off, with string, tags and pins | <img src="assets/cuttingmat/preview.png" width="320" alt="Paper houses on a cutting mat with a red string through them"> |
| [pieces](src/video_frames/cuttingmat/pieces.py) and [props](assets/cuttingmat/props.png) | Headlines, cards, tags, badges, photos, houses, and small things such as a telephone | <img src="assets/cuttingmat/pieces.png" width="320" alt="Every kind of paper piece"> |
| [more props](assets/cuttingmat/journey.png) | A message on its way: parcel, data centre with its front on or off, rack, chip, key, dice, birthday card, shoe shop | <img src="assets/cuttingmat/journey.png" width="320" alt="Parcel, data centre, rack, chip, drawer, birthday card, key, dice, television, drop and shoe shop"> |
| [hatch](src/video_frames/cuttingmat/layouts.py) and [receipt](src/video_frames/cuttingmat/pieces.py) | A counter in a brick wall whose shutter goes up, and a torn slip for an order or a bill | <img src="assets/cuttingmat/hatch.png" width="320" alt="A closed and an open hatch with the sign API, and a bill"> |
| [layouts](src/video_frames/cuttingmat/layouts.py) | Chats, code, flows, loops, tables, charts, networks, attention, a context window | <img src="assets/cuttingmat/attention.png" width="320" alt="Strings from the word bank to river and muddy"> |
| [intro and outro](src/video_frames/cuttingmat/bookends.py) | Openings and end screens with the row of episodes | <img src="assets/cuttingmat/intro.png" width="320" alt="Episode title made of paper strips"> |
| [thumbnail](src/video_frames/cuttingmat/thumbnail.py) | Up to three lines of large words beside a picture | <img src="assets/cuttingmat/thumbnail.png" width="320" alt="What is this? beside a paper house"> |

### The envelope

A complete look for stories: flat colours, one ink outline and hand lettering, like drawings on
writing paper. One envelope comes back in every chapter, and red always means "this part travels
for free". See [Use the envelope](#use-the-envelope).

| Asset | Use it for | Preview |
| --- | --- | --- |
| [**envelope**](src/video_frames/envelope/stage.py) | Pages of drawings that slide past, telephones that ring, arrows and words that write themselves | <img src="assets/envelope/preview.png" width="320" alt="A missed call between two people"> |
| [the diagram](src/video_frames/envelope/stage.py) | A message with an inside that costs money and an outside that is free | <img src="assets/envelope/envelope.png" width="320" alt="Grey envelope in a red frame"> |
| [people and things](src/video_frames/envelope/pieces.py) | People, telephones, a clock, speech bubbles | <img src="assets/envelope/people.png" width="320" alt="Five people, two milk cans, telephones and a clock"> |
| [letters and labels](src/video_frames/envelope/pieces.py) | Letters, stamps, piles, rule cards, tags, boxes | <img src="assets/envelope/letters.png" width="320" alt="Letters, a stamp, piles and cards"> |
| [chapter card](src/video_frames/envelope/bookends.py) | One and a half seconds between chapters | <img src="assets/envelope/chapter.png" width="320" alt="Wire, 1956, above the envelope"> |
| [title](src/video_frames/envelope/bookends.py) | The series question, then the title of the video | <img src="assets/envelope/title.png" width="320" alt="Title written on an envelope"> |
| [outro](src/video_frames/envelope/bookends.py) | Slots for YouTube's end screen | <img src="assets/envelope/outro.png" width="320" alt="A video slot and a subscribe slot"> |
| [thumbnail](src/video_frames/envelope/bookends.py) | Large words beside a drawing | <img src="assets/envelope/thumbnail.png" width="320" alt="Don't pick up, beside a ringing phone"> |

### Shorts

Upright frames, 1080 by 1920, for YouTube Shorts. Code and terminals are flat, systems are 3D
blocks, and both share one dark page, font and pair of colours, so a series can switch between
them. See [Use the shorts look](#use-the-shorts-look).

| Asset | Use it for | Preview |
| --- | --- | --- |
| [**blocks**](src/video_frames/shorts/blocks.py) | Servers, queues, lists and copies of an app as 3D blocks that appear, stack up, get knocked out and come back | <img src="assets/shorts/preview.png" width="160" alt="Ten blocks with question marks below the words Who gets it?"> <img src="assets/shorts/answer.png" width="160" alt="Two queues uncovered, and the average waits"> |
| [**editor and terminal**](src/video_frames/shorts/code.py) | Code with marked rows, commands that are typed and answer, and cards that hide a queue | <img src="assets/shorts/coding.png" width="160" alt="Two lines of Python and the flag of India"> <img src="assets/shorts/terminal.png" width="160" alt="A command and its answer in a terminal"> |
| [stage](src/video_frames/shorts/stage.py) | The hook, notes, numbers that count up, and a bar that gives viewers time to guess | <img src="assets/shorts/servers.png" width="160" alt="A title, cards and two numbers"> <img src="assets/shorts/interview-answer.png" width="160" alt="Two pointers on a list of five blocks"> |

### Around the video

| Asset | Use it for | Preview |
| --- | --- | --- |
| [**intro**](src/video_frames/intro/template.py) | Series openings: a question mark in a dotted box turns into the episode's topic | <img src="assets/intro/preview.png" width="320" alt="Episode title beside an icon, above a row of episodes"> |
| [**outro**](src/video_frames/outro/template.py) | Closings with free slots for YouTube's end screen | <img src="assets/outro/preview.png" width="320" alt="Two video slots and a subscribe slot under a heading"> |
| [**thumbnail**](src/video_frames/thumbnail/template.py) | YouTube thumbnails from a few words and one of seven kinds of picture | <img src="assets/thumbnail/preview.png" width="320" alt="The words What is this? beside a box labelled ML"> |

### Data collection

| Asset | Use it for | Preview |
| --- | --- | --- |
| [**browser**](src/video_frames/browser/template.py) | Forms, dashboards and error pages, with typing and clicks | <img src="assets/browser/preview.png" width="320" alt="Sign-in form in a browser"> |
| [**sequence**](src/video_frames/sequence/template.py) | Logins, sessions, tokens and API calls, step by step | <img src="assets/sequence/preview.png" width="320" alt="Messages between browser, API and databases"> |
| [**schema**](src/video_frames/schema/template.py) | Database tables, keys and relationships | <img src="assets/schema/preview.png" width="320" alt="Five tables joined by lines"> |

### Data preprocessing

| Asset | Use it for | Preview |
| --- | --- | --- |
| [**cluster**](src/video_frames/cluster/template.py) | Kubernetes nodes and pods that start, crash and move | <img src="assets/cluster/preview.png" width="320" alt="Three nodes with pods, one failed"> |

### Argo

| Asset | Use it for | Preview |
| --- | --- | --- |
| [**gitops**](src/video_frames/gitops/template.py) | How Argo CD works: a commit or a manual change, then a sync back to Git | <img src="assets/gitops/preview.png" width="320" alt="Git and cluster panels with Argo CD between them"> |
| [**argocd**](src/video_frames/argocd/template.py) | One Argo CD app: its resource tree, health and sync status | <img src="assets/argocd/preview.png" width="320" alt="Resource tree of an Argo CD app"> |
| [**workflow**](src/video_frames/workflow/template.py) | Argo Workflows: a DAG with retries, fan-out, skipped and failed tasks, plus a timeline | <img src="assets/workflow/preview.png" width="320" alt="Workflow DAG above a timeline"> |
| [**rollout**](src/video_frames/rollout/template.py) | Argo Rollouts: canary with analysis and automatic abort, or blue-green | <img src="assets/rollout/preview.png" width="320" alt="Traffic split between the stable and canary versions"> |
| [**diagram**](src/video_frames/diagram/template.py) with `send` | Argo Events: events travelling from a source to a trigger | <img src="assets/diagram/events.png" width="320" alt="Events moving through an event bus to a workflow"> |

`workflow` works out its own timing from the order of the tasks. To place a DAG by
hand and time each step yourself, use `diagram` with `status`. The icons are generic,
not Argo's logos.

### Data modelling

| Asset | Use it for | Preview |
| --- | --- | --- |
| [**network**](src/video_frames/network/template.py) | Neural networks: forward and backward passes | <img src="assets/network/preview.png" width="320" alt="Signal moving through a neural network"> |
| [**matrix**](src/video_frames/matrix/template.py) | Confusion matrix, correlation, attention, convolution | <img src="assets/matrix/preview.png" width="320" alt="Confusion matrix with one cell highlighted"> |

Most folders in `assets/` have a `demo.mp4`, and some have more stills. The names and
numbers in the demos are made up.

## Setup

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -e .
```

The cutting mat, the envelope and the shorts look are drawn with Skia. On Linux it also needs two system libraries:
`sudo apt install libegl1 libgl1`.

## Render

```bash
frames                      # stills for every asset
frames terminal             # stills for one
frames terminal --video     # stills and demo clip
```

Video frames are drawn in up to 4 processes at once. `--workers 2` uses fewer, which
also needs less memory. The file comes out the same either way.

Run it from the repo root. Files go to `assets/<template>/`.

## Make thumbnails

List them in a JSON file:

```json
[
  {"name": "EP01", "text": "What *is* this?", "badge": "Episode 1",
   "art": {"kind": "flow", "label": "ML"}},
  {"name": "EP03", "text": "It only *guesses?*", "badge": "Episode 3", "accent": "yellow",
   "art": {"kind": "prompt", "text": "on the muddy"}}
]
```

```bash
thumbnail episodes.json             # thumbnails/EP01.png, thumbnails/EP03.png
thumbnail episodes.json --only EP03
thumbnail episodes.json --jpg
```

Files are 3840x2160, the size YouTube recommends. Words between asterisks get the accent
colour, and the text is as large as it fits. The kinds of picture are `flow`, `pixels`,
`prompt`, `room`, `loop`, `symbol` (an icon) and `picture` (an image file); their options
are in [art.py](src/video_frames/thumbnail/art.py). `frames thumbnail` also draws the
examples at the small sizes at which viewers see them.

## Use in a video

Run `pip install -e <path to this repo>` in your video project, then draw the
template inside a scene. `S` is the speech length in seconds:

```python
from video_frames.diagram import Diagram, Link, Node
from video_frames.title import Title

HEADING = Title("Nodes trust the registry", box=(120, 60, 1680, 120), title_size=64, line=False)
MAP = Diagram(
    nodes=[Node("worker", "worker-1", "10.20.0.11", icon="server", pos=(0, 0)),
           Node("registry", "Registry", icon="lock", pos=(1, 0))],
    links=[Link("worker", "registry", "TLS", icon="lock", color="green")],
    box=(300, 300, 1320, 500),
)

def scene(fr, t, S, T):
    HEADING.draw(fr.img, t, at=0.0)
    MAP.draw(fr.img, t,
             at={"registry": 0.3 * S, "worker>registry": 0.5 * S},
             highlight={"registry": 0.8 * S})
```

Create templates once, outside the scene function; drawing is then fast.

To write an MP4 the same way, pass `encode` a function that returns the whole frame
for a time. It draws on several cores, so the frame must depend only on `t`. On macOS
and Windows, define the function at the top level of a module and call `encode` under
`if __name__ == "__main__":`.

```python
from pathlib import Path
from video_frames.shared.video import encode

encode(Path("video.mp4"), frame, seconds=12)
```

**Cues** set when things happen: `at` (appears), `highlight`, and others such as
`change`, `click` or `move`. A cue is a start time in seconds, a `(start, end)`
pair, or `None`. The example at the top of each `template.py` shows its cues.

**Options** shared by all: `theme` (`paper`, `slate`, `mocha`, `tokyonight`), `box`, and
`scale` (2 for 4K). `slate` is a light theme with dark strokes and muted accents; paint
`SLATE_BACKDROP` from `shared/themes.py` behind it.

**Errors** name the problem and what to change: text that doesn't fit, boxes that
overlap or run off the frame, lines that cross a box, or a cue for something that
isn't there. Layout problems show up when the asset is created, before any frame
is rendered.

For a video editor, use the files with a transparent background: the icons in
`assets/icons/`, and the empty terminal window in `assets/terminal/`.

## Use the cutting mat

A scene is a function that puts pieces on a stage. Give each piece its middle, a tilt in
degrees, and the times at which it lands and gets swept off:

```python
from functools import partial
from pathlib import Path

from video_frames.cuttingmat import still
from video_frames.cuttingmat.pieces import RED, WHITE, headline, house, tag
from video_frames.shared.video import encode

def scene(S):
    S.put(house(), 700, 800, -3, at=0.2, scale=2.4)
    S.put(headline("WHAT WILL IT SELL FOR?", 66, RED, WHITE), 1350, 330, -2, at=1.0, gone=5)
    S.put(tag("170,000", 52), 1350, 560, 5, at=2.0, wiggle=3.0)
    S.string([(900, 600), (1180, 560)], at=2.4)

still(scene, 4).save("frame.png")                              # scale=2 for 4K
encode(Path("video.mp4"), partial(still, scene), seconds=6)
```

Rules of the look: nothing fades, paper drops, slides and is swept off. Paper moves 12 times a
second, as in stop motion, while string moves smoothly. Yellow marks what we are asking about.
Vellum paper laid on top (`vellum`) puts something in the background. Keep text at 30 or larger, so
it can be read on a phone. `still(..., caption="...")` adds the spoken words at the bottom;
keep pieces above y=985 then.

`frames cuttingmat` renders every piece, prop, icon and layout with its name.

## Use the envelope

A scene is a function that puts pieces on a stage, as in the cutting mat. The page is 1600 by
900 units, whatever the size of the video:

```python
from functools import partial
from pathlib import Path

from video_frames.envelope import still
from video_frames.envelope.pieces import RED, YELLOW, bubble, mobile, person
from video_frames.shared.video import encode

def scene(S):
    S.ground()
    S.put(person(YELLOW, "cap"), 300, 570, at=0.2, scale=1.2, bob=True)
    S.put(mobile([("missed call", 26, RED)]), 800, 460, at=0.6, scale=1.3, ring=1.2)
    S.rings(800, 180, at=1.2)
    S.arrow((420, 430), (640, 430), at=1.2, free=True)
    S.put(bubble("“I am here.”"), 300, 320, at=2.2)

still(scene, 4).save("frame.png")                              # scale=2 for 4K
encode(Path("video.mp4"), partial(still, scene), seconds=6)
```

`with S.shot(start, end) as on:` turns a page: what is inside slides in, and out again. Rules of
the look: red is only for the part of a message that travels for free, grey for the part that is
paid for. No shadows and no fades. `frames envelope` renders every piece.

## Use the shorts look

A scene is a function that draws on a stage. The page is 1080 by 1920 units, whatever the size of
the video:

```python
from functools import partial
from pathlib import Path

from video_frames.shared.video import encode
from video_frames.shorts import Blocks, still
from video_frames.shorts.look import GREEN

def scene(S):
    S.tag("plain linux")
    S.title("I killed it.", "*It came back.*", at=[0, 2])
    with Blocks.fit(S, 3, 1, y=850) as b:
        b.floor(3, 1)
        b.block(0, 0, label="app")
        b.block(1, 0, label="app")
        b.block(2, 0, label="app", gone=0.6)
        b.block(2, 0, GREEN, label="app", at=2)
    S.timer(at=3, seconds=2)

still(scene, 2.5).save("frame.png")                            # scale=2 for 2160x3840
encode(Path("video.mp4"), partial(still, scene, scale=2), seconds=5)
```

Words between `*asterisks*` are green, words between `_underscores_` grey. Green is the answer and
amber the problem. What starts at 0 is there on the first frame, because a hook cannot wait. Keep
everything inside `LEFT`, `TOP`, `RIGHT` and `BOTTOM` from
[look.py](src/video_frames/shorts/look.py): YouTube covers the rest with its title and buttons.
The margins are an estimate, so check them on a phone.

## Project structure

```
src/video_frames/
  terminal/          one folder per asset, all built the same way
    template.py        the asset itself
    demo.py            sample content that `frames` renders
  card/  chart/  code/  diagram/  ...
  cuttingmat/        the paper look, with its own drawing code and fonts
  envelope/          the ink drawing look; shares the cutting mat's drawing code
  shorts/            the upright look for Shorts; shares the cutting mat's drawing code
  shared/            code used by every asset
    pen.py             shapes, text and icons drawn on a frame
    draw.py            fonts, text wrapping, boxes
    themes.py          colours
    timing.py          cues and easing
    icons.py           the icons
    dotted.py          dotted outlines and lines
    trail.py           row of episodes in intro and outro
    window.py          window frame for terminal, code and browser
    status.py          pending, running, succeeded, failed
    layout.py          placing boxes, checking names
    video.py           FFmpeg encoding
    fonts/
  cli.py             the `frames` command
assets/
  terminal/          rendered output, same name as the asset
```

## Add an asset

1. Create `src/video_frames/<name>/` with an `__init__.py` that exports the
   template's classes.
2. Write `template.py`. Give the class a `draw(img, t, ..., alpha=1.0)` method
   that draws onto an RGBA frame and depends only on its arguments. Use `Pen` from
   `shared/pen.py`: it takes 1080p pixels and handles 4K and smooth edges.
3. Write `demo.py` with `stills()`, `frame(t)` and `SECONDS`. Copy
   [the steps demo](src/video_frames/steps/demo.py) as a start.
4. Run `frames <name> --video` and add a row to the table at the top.

A template that doesn't move, such as `thumbnail`, needs only `stills()`. The command finds
new folders by itself. Move code into `shared/` once a second
template needs it.
