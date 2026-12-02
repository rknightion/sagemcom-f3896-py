import logging
import os
import ssl

import aiohttp
import pytest_asyncio

from sagemcom_f3896_client.client import SagemcomModemSessionClient

LOG = logging.getLogger(__name__)


@pytest_asyncio.fixture
async def client():
    """
    Build a client using settings from environment variable, without requiring a context manager.
    """
    modem_url = os.environ.get("MODEM_URL", None)
    if not modem_url:
        LOG.info("MODEM_URL environment variable is not set, using default")
        modem_url = "https://192.168.100.1"

    modem_password = os.environ.get("MODEM_PASSWORD")
    assert modem_password, "MODEM_PASSWORD environment variable is not set"

    ssl_ctx = ssl.create_default_context()
    ssl_ctx.check_hostname = False
    ssl_ctx.verify_mode = ssl.CERT_NONE

    conn = aiohttp.TCPConnector(ssl=ssl_ctx)
    async with aiohttp.ClientSession(connector=conn) as session:
        client = SagemcomModemSessionClient(session, modem_url, modem_password)
        try:
            yield client
        finally:
            await client._logout()
