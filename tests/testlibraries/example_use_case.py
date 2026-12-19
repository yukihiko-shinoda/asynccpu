# SPDX-FileCopyrightText: Copyright (c) 2021 Yukihiko Shinoda
# SPDX-License-Identifier: MIT
"""Run the example use case of ProcessTaskPoolExecutor for E2E testing in case of cancel."""

from __future__ import annotations

import asyncio
import os
import time
from logging import DEBUG
from logging import getLogger
from logging.handlers import QueueHandler
from typing import TYPE_CHECKING
from typing import Any
from typing import Callable
from typing import Generator

import pytest

from asynccpu import ProcessTaskPoolExecutor
from tests.testlibraries import SECOND_WAIT_FOR_STARTING_TO_WAIT_FOR_SENDING_AFTER_SIMULATE_CTRL_C
from tests.testlibraries.cpu_bound import process_cpu_bound
from tests.testlibraries.future_waiter import FutureWaiter
from tests.testlibraries.local_socket import LocalSocket

if TYPE_CHECKING:
    import queue
    from asyncio.futures import Future
    from logging import LogRecord


async def create_example_process_tasks(executor: ProcessTaskPoolExecutor, number_of_tasks: int) -> list[Future[str]]:
    """Create example process tasks."""
    futures: list[Future[str]] = []
    for task_id in range(number_of_tasks):
        futures.append(executor.create_process_task(process_cpu_bound, task_id))
        # In case of new window in Windows, this method seems to occupy CPU resource in case when without sleep.
        # Otherwise, this method never releases CPU resource until all of CPU bound process finish.
        # Reason: This process may runs as asyncio task that cannot log by logger.
        print("Sleep")  # noqa: T201
        await asyncio.sleep(0.001)
    return futures


async def example_use_case(
    queue_logger: queue.Queue[LogRecord] | None = None,
    configurer: Callable[[], Any] | None = None,
    number_of_tasks: int = 10,
) -> list[str]:
    """Run the example use case of ProcessTaskPoolExecutor for E2E testing."""
    with ProcessTaskPoolExecutor(
        max_workers=3,
        cancel_tasks_when_shutdown=True,
        queue=queue_logger,
        configurer=configurer,
    ) as executor:
        futures = await create_example_process_tasks(executor, number_of_tasks)
        return await asyncio.gather(*futures)


def _create_task(
    executor: ProcessTaskPoolExecutor,
    task_id: int,
    on_ready: Callable[[], None] | None,
) -> Future[str]:
    future = executor.create_process_task(process_cpu_bound, task_id)
    if task_id == 0 and on_ready is not None:
        on_ready()
    return future


def example_use_case_method(
    queue_logger: queue.Queue[LogRecord] | None = None,
    on_ready: Callable[[], None] | None = None,
) -> Generator[str, None, None]:
    """Run the example use case of ProcessTaskPoolExecutor for E2E testing."""
    with ProcessTaskPoolExecutor(max_workers=3, cancel_tasks_when_shutdown=True, queue=queue_logger) as executor:
        futures = [_create_task(executor, task_id, on_ready) for task_id in range(10)]
        FutureWaiter.wait(futures)
        return (future.result() for future in futures)


def example_use_case_cancel_repost_process_id(
    queue_sub: queue.Queue[LogRecord] | None = None,
    queue_main: queue.Queue[LogRecord] | None = None,
) -> None:
    """Run the example use case of ProcessTaskPoolExecutor for E2E testing in case of cancel."""
    if queue_main:
        logger = getLogger()
        logger.addHandler(QueueHandler(queue_main))
        logger.setLevel(DEBUG)
    results = example_use_case_method(queue_sub, on_ready=lambda: LocalSocket.send(str(os.getpid())))
    results_string = repr(results)
    # Without sleep, it's so early that test function can't start waiting for sending after simulate Ctrl-C.
    time.sleep(SECOND_WAIT_FOR_STARTING_TO_WAIT_FOR_SENDING_AFTER_SIMULATE_CTRL_C)
    LocalSocket.send(results_string)
    pytest.fail(results_string)
