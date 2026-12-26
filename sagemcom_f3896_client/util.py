import logging
import os

from sagemcom_f3896_client import SagemcomModemClient

LOG = logging.getLogger(__name__)


def build_client(
    *args,
    base_url: str | None = None,
    password: str | None = None,
    require_password: bool = True,
    **kwargs,
):
    modem_url = base_url or os.environ.get("MODEM_URL")
    if not modem_url:
        LOG.debug("MODEM_URL environment variable is not set, using default")
        modem_url = "https://192.168.100.1"

    modem_password = password if password is not None else os.environ.get("MODEM_PASSWORD")
    if not modem_password:
        if require_password:
            raise ValueError("MODEM_PASSWORD environment variable is not set")
        modem_password = ""

    return SagemcomModemClient(modem_url, modem_password, *args, **kwargs)
