"""A global request-start interval shared by concurrent crawl workers."""

import asyncio
import time


class Pacer:
    def __init__(self, delay):
        self.delay = delay
        self.next = 0
        self.lock = asyncio.Lock()

    async def wait(self):
        async with self.lock:
            await asyncio.sleep(max(0, self.next - time.monotonic()))
            self.next = time.monotonic() + self.delay
