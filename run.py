#!/usr/bin/env python3
"""Run the RFC 9891 Tariff Server."""

from tariff_server.app import create_app

app = create_app()

if __name__ == "__main__":
    app.run(host="0.0.0.0", port=8091, debug=True)
