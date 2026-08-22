"""
Root pytest bootstrap.

Why this exists: pytest's prepend import mode inserts each collected
test file's basedir at sys.path[0]. Collecting
mcp_server/rag/vector_store/test_filter.py (a directory without an
__init__.py) puts mcp_server/rag/vector_store FIRST on sys.path, whose
config.py then shadows the project-root config.py for every module
imported afterwards ("cannot import name 'MISTRAL_API_KEY' from
'config'"). This file runs before ANY test is collected, so we pin the
repo root at sys.path[0] and cache the real root config module up
front -- after that, later sys.path shuffling cannot change what
`import config` resolves to.
"""

import os
import sys

PROJECT_ROOT = os.path.dirname(os.path.abspath(__file__))
if PROJECT_ROOT in sys.path:
    sys.path.remove(PROJECT_ROOT)
sys.path.insert(0, PROJECT_ROOT)

import config  # noqa: E402,F401  (pre-cache the genuine root config)
