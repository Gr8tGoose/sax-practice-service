"""Validation rules shared by account features."""

import re


USERNAME_PATTERN = re.compile(r"[A-Za-z0-9_]{3,50}\Z")
