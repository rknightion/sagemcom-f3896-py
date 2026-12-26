from sagemcom_f3896_client.models import EventLogItem


def format_log_entries(logs: list[EventLogItem]):
    for entry in logs:
        yield f"{' ' * 8}<tr><td>{entry.time.ctime()}</td><td>"
        if entry.priority == "error":
            yield f"<strong>{entry.priority}</strong>"
        else:
            yield entry.priority

        yield f"</td><td>{entry.message}</td></tr>"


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
