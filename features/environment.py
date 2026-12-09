import os
import sys

_ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), '..'))
_DESKTOP = os.path.join(_ROOT, 'desktop')
for _p in (_DESKTOP, _ROOT):
    if _p not in sys.path:
        sys.path.insert(0, _p)
