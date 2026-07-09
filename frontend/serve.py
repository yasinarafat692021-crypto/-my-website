"""
Standalone static file server for the ChronoCart frontend dashboard.
Run this separately from the backend API (backend/run.py), e.g.:

    cd frontend
    python serve.py

It serves index.html at / and static assets at /static/*.
The frontend JS calls the backend API at /api/* — if you run this server
on a different port than the backend, set up a reverse proxy (e.g. nginx)
or run them on the same origin in production. For local dev, the simplest
path is to also serve the API from the same Flask app — see README.md.
"""
from flask import Flask, render_template

app = Flask(__name__, template_folder="templates", static_folder="static")


@app.route("/")
def index():
    return render_template("index.html")


if __name__ == "__main__":
    app.run(host="0.0.0.0", port=8080, debug=True)
