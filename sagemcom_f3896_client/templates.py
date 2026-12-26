import html
from collections.abc import Iterator

from sagemcom_f3896_client.models import EventLogItem


def format_log_entries(logs: list[EventLogItem]) -> Iterator[str]:
    for entry in logs:
        time_text = html.escape(entry.time.ctime(), quote=True)
        priority_text = html.escape(entry.priority, quote=True)
        message_text = html.escape(entry.message, quote=True)
        priority_cell = (
            f"<strong>{priority_text}</strong>" if entry.priority == "error" else priority_text
        )
        yield f"{' ' * 8}<tr><td>{time_text}</td><td>{priority_cell}</td><td>{message_text}</td></tr>"


def index_template(logs: list[EventLogItem]) -> str:
    return f"""<!DOCTYPE html>
        <html lang="en">
            <head>
                <meta charset="utf-8">
                <meta name="viewport" content="width=device-width, initial-scale=1">
                <title>Sagemcom F3896</title>
                <style>
                    body {{
                        font-family: helvetica, arial, sans-serif;
                    }}

                    strong {{
                        font-weight: bold;
                    }}

                    table {{
                        font-size: 75%;
                    }}

                    caption {{
                        font-weight: bold;
                        padding: 0 0.5em 0.5em;
                        text-align: left;
                    }}

                    thead th {{
                        font-weight: bold;
                        padding: 0.5em;
                        text-align: left;
                    }}

                    td {{
                        padding: 0 0.5em;
                    }}
                </style>
            </head>
            <body>
                <main>
                    <h1>SagemCom F3896</h1>
                    <p><a href="/metrics">Metrics</a></p>
                    <table>
                        <caption>Event log</caption>
                        <thead>
                        <tr><th scope="col">Time</th><th scope="col">Priority</th><th scope="col">Message</th></tr>
                        </thead>
                        <tbody>
                        {"".join(list(format_log_entries(logs)))}
                        </tbody>
                    </table>
                </main>
                <footer>
                    <p>
                        <small>F3896 exporter <a href="https://github.com/rknightion/sagemcom-f3896-py">github.com/rknightion/sagemcom-f3896-py</a></small>
                    </p>
                </footer>
            </body>
        </html>"""
