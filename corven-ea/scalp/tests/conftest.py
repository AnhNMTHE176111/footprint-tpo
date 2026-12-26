# -*- coding: utf-8 -*-
"""Cho phép `import sim` từ thư mục cha (corven-ea/scalp)."""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
