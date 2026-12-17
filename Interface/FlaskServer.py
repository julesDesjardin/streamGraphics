import queue
import flask
import threading

REPLY_TIMEOUT = 20  # seconds the Tk thread has to answer a request


class FlaskServer:
    def __init__(self, port, queueCompetitorsInput, queueButtons, queueReload):
        self.port = port
        self.queueCompetitorsInput = queueCompetitorsInput
        self.queueButtons = queueButtons
        self.queueReload = queueReload
        self.app = flask.Flask(__name__)

        self.app.add_url_rule(
            "/competitors",
            "competitors",
            self.competitorsCallback,
            methods=["GET"],
        )

        self.app.add_url_rule(
            "/button",
            "button",
            self.buttonCallback,
            methods=["POST"],
        )

        self.app.add_url_rule(
            "/reload",
            "reload",
            self.reloadCallback,
            methods=["POST"],
        )

    def start(self):
        thread = threading.Thread(target=self.run, daemon=True)
        thread.start()

    def run(self):
        self.app.run(
            port=self.port
        )

    def ask(self, requestQueue, item):
        # Every request carries its own reply queue, so answers can never be mixed up between requests
        reply = queue.Queue(maxsize=1)
        requestQueue.put((item, reply))
        try:
            return True, reply.get(timeout=REPLY_TIMEOUT)
        except queue.Empty:
            return False, None

    def competitorsCallback(self):
        venues = flask.request.args.getlist("venue")
        rooms = flask.request.args.getlist("room")
        events = flask.request.args.getlist("event")
        rounds = flask.request.args.getlist("round")
        groups = flask.request.args.getlist("group")

        data = []
        for i in range(min(len(venues), len(rooms), len(events), len(rounds), len(groups))):
            data.append((venues[i], rooms[i], events[i], rounds[i], groups[i]))

        answered, result = self.ask(self.queueCompetitorsInput, data)
        if not answered:
            return flask.jsonify({"status": "timeout"}), 504
        if result is None:
            return flask.jsonify({"status": "error"}), 500
        return flask.jsonify({"status": "ok", "result": result})

    def buttonCallback(self):
        payload = flask.request.get_json(force=True, silent=True)
        try:
            camera = payload["camera"]
            buttonId = int(payload["buttonId"])
        except (KeyError, TypeError, ValueError):
            return flask.jsonify({"status": "error", "message": "camera and an integer buttonId are required"}), 400

        print(f"{camera=}, {buttonId=}")
        self.queueButtons.put({"camera": camera, "buttonId": buttonId})

        return flask.jsonify({"status": "ok"})

    def reloadCallback(self):
        answered, ok = self.ask(self.queueReload, None)
        if not answered:
            return flask.jsonify({"status": "timeout"}), 504
        if not ok:
            return flask.jsonify({"status": "error"}), 500
        return flask.jsonify({"status": "ok"})
