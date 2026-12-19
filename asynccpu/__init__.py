# SPDX-FileCopyrightText: Copyright (c) 2021 Yukihiko Shinoda
# SPDX-License-Identifier: MIT
"""Top-level package for Asynchronous CPU."""

from __future__ import annotations

__email__ = "yuk.hik.future@gmail.com"
__version__ = "1.4.0"

from asynccpu.process_task_pool_executor import *  # noqa: F403

__all__: list[str] = []
__all__ += process_task_pool_executor.__all__  # type:ignore[name-defined] # noqa: F405 pylint: disable=undefined-variable
