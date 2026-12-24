# @Author: VU Anh Tuan
# @Date:   2026-12-24 12:19:28
# @Email:  anh-tuan.vu@outlook.com
# @Last Modified by:   VU Anh Tuan
# @Last Modified time: 2026-12-24 12:25:11
"""
Define application exceptions.
"""


class FieldParsingError(Exception):
    """Represent an error raised when parsing or validating a field."""

    def __init__(self, field: str, message: str) -> None:
        self.field = field
        self.message = message
        super().__init__(message)
