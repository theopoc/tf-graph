import argparse
from flask import Flask, jsonify, render_template, request
from parser import build_graph

app = Flask(__name__)
_tf_root: str | None = None


@app.route("/")
def index():
    return render_template("index.html")


@app.route("/api/graph")
def graph():
    filter_str = request.args.get("filter") or None
    tf_root = request.args.get("dir") or _tf_root
    return jsonify(build_graph(filter_str, tf_root))


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--tf-root", default=None, help="Path to terraform directory")
    parser.add_argument("--port", type=int, default=5000)
    args = parser.parse_args()
    _tf_root = args.tf_root
    app.run(host="0.0.0.0", port=args.port, debug=False)
