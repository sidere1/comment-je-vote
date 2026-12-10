"""Version identifier for the counting engine.

The application service pins the exact ``algorithm_version`` that produced
a ``CalculationRun`` so that:

- a result is reproducible from the recorded inputs, configuration and this
  version, and
- a correction to the algorithm bumps this version and therefore forces a
  *new* calculation run instead of silently re-using an old one.

Bump this constant only when the observable behaviour of any counting
method changes.
"""

__version__ = "1.0.0"

VERSION = __version__
