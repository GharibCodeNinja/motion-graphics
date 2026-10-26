"""hfkit: reusable HyperFrames building blocks.

A video is a storyboard (storyboard.json): a grid of beats and a list of components with parameters. kit_build.py turns it into
index.html + timeline.json. Each component is one idea from the style library (a kinetic hook, a flip phrase, a chat-to-CRM demo, a
coin chart, a stress-to-calm silhouette...), parameterised by text, palette and timing, and each one registers its own sound events.
"""
from .core import Grid, Video, COMPONENTS, component  # noqa: F401
from . import components  # noqa: F401  (registers every component)
