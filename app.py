from datetime import date, datetime
from flask import Flask, redirect, render_template_string, request, url_for
from flask_sqlalchemy import SQLAlchemy

app = Flask(__name__)
app.config["SQLALCHEMY_DATABASE_URI"] = "sqlite:///stage2.db"
app.config["SQLALCHEMY_TRACK_MODIFICATIONS"] = False
db = SQLAlchemy(app)


class Venue(db.Model):
    __tablename__ = "venues"

    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String, nullable=False)
    capacity = db.Column(db.Integer)
    events = db.relationship("Event", back_populates="venue", cascade="all, delete-orphan")


class Host(db.Model):
    __tablename__ = "hosts"

    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String, nullable=False)
    email = db.Column(db.String)
    events = db.relationship("Event", back_populates="host", cascade="all, delete-orphan")


class Event(db.Model):
    __tablename__ = "events"

    id = db.Column(db.Integer, primary_key=True)
    title = db.Column(db.String, nullable=False)
    date = db.Column(db.Date, nullable=False)
    venue_id = db.Column(db.Integer, db.ForeignKey("venues.id"), nullable=False)
    host_id = db.Column(db.Integer, db.ForeignKey("hosts.id"), nullable=False)
    venue = db.relationship("Venue", back_populates="events")
    host = db.relationship("Host", back_populates="events")


def seed():
    if Venue.query.count() or Host.query.count() or Event.query.count():
        return
    venues = [
        Venue(name="Grand Hall", capacity=500),
        Venue(name="Skyline Terrace", capacity=200),
        Venue(name="Riverside Pavilion", capacity=350),
    ]
    hosts = [
        Host(name="Alice Johnson", email="alice@example.com"),
        Host(name="Marcus Lee", email="marcus@example.com"),
    ]
    db.session.add_all(venues + hosts)
    db.session.flush()
    event = Event(
        title="Launch Event",
        date=date.today(),
        venue=venues[0],
        host=hosts[0],
    )
    db.session.add(event)
    db.session.commit()


with app.app_context():
    db.create_all()
    seed()


EVENTS_HTML = """
<!doctype html>
<html lang=\"en\">
<head>
    <meta charset=\"utf-8\">
    <title>Events</title>
    <style>
        body { font-family: Arial, sans-serif; margin: 32px; background: #f7f7f7; }
        h1 { margin-bottom: 8px; }
        nav a { margin-right: 12px; color: #0d6efd; text-decoration: none; }
        form, table { background: #fff; border: 1px solid #ddd; padding: 16px; border-radius: 6px; }
        form { margin-bottom: 24px; }
        label { display: block; margin-top: 12px; font-weight: bold; }
        input, select { width: 100%; padding: 8px; margin-top: 4px; box-sizing: border-box; }
        button { margin-top: 12px; padding: 8px 16px; border: none; background: #0d6efd; color: #fff; border-radius: 4px; cursor: pointer; }
        button.delete { background: #dc3545; }
        table { width: 100%; border-collapse: collapse; }
        th, td { padding: 8px; border-bottom: 1px solid #eee; text-align: left; }
        tr:hover { background: #fafafa; }
        .row-actions { display: flex; gap: 8px; }
    </style>
</head>
<body>
    <h1>Events</h1>
    <nav>
        <a href=\"{{ url_for('events') }}\">Events</a>
        <a href=\"{{ url_for('report') }}\">Report</a>
        <a href=\"{{ url_for('schema') }}\">Schema</a>
    </nav>
    <form action=\"{{ url_for('save_event') }}\" method=\"post\">
        <h2>{{ ('Edit Event #' ~ edit_event.id) if edit_event else 'Create Event' }}</h2>
        <input type=\"hidden\" name=\"event_id\" value=\"{{ edit_event.id if edit_event else '' }}\">
        <label for=\"title\">Title</label>
        <input id=\"title\" name=\"title\" required value=\"{{ edit_event.title if edit_event else '' }}\">
        <label for=\"date\">Date</label>
        <input id=\"date\" name=\"date\" type=\"date\" required value=\"{{ edit_event.date.isoformat() if edit_event else '' }}\">
        <label for=\"venue_id\">Venue</label>
        <select id=\"venue_id\" name=\"venue_id\" required>
            <option value=\"\" disabled {{ 'selected' if not edit_event else '' }}>Select venue</option>
            {% for venue in venues %}
            <option value=\"{{ venue.id }}\" {% if edit_event and venue.id == edit_event.venue_id %}selected{% endif %}>{{ venue.name }} ({{ venue.capacity }})</option>
            {% endfor %}
        </select>
        <label for=\"host_id\">Host</label>
        <select id=\"host_id\" name=\"host_id\" required>
            <option value=\"\" disabled {{ 'selected' if not edit_event else '' }}>Select host</option>
            {% for host in hosts %}
            <option value=\"{{ host.id }}\" {% if edit_event and host.id == edit_event.host_id %}selected{% endif %}>{{ host.name }}</option>
            {% endfor %}
        </select>
        <button type=\"submit\">{{ 'Update Event' if edit_event else 'Add Event' }}</button>
        {% if edit_event %}
        <a href=\"{{ url_for('events') }}\">Cancel</a>
        {% endif %}
    </form>
    <table>
        <thead>
            <tr>
                <th>ID</th>
                <th>Title</th>
                <th>Date</th>
                <th>Venue</th>
                <th>Host</th>
                <th>Actions</th>
            </tr>
        </thead>
        <tbody>
            {% for event in events %}
            <tr>
                <td>{{ event.id }}</td>
                <td>{{ event.title }}</td>
                <td>{{ event.date.strftime('%Y-%m-%d') }}</td>
                <td>{{ event.venue.name }}</td>
                <td>{{ event.host.name }}</td>
                <td>
                    <div class=\"row-actions\">
                        <a href=\"{{ url_for('events', edit_id=event.id) }}\">Edit</a>
                        <form action=\"{{ url_for('delete_event', eid=event.id) }}\" method=\"post\" style=\"margin:0;\" onsubmit=\"return confirm('Delete this event?');\">
                            <button class=\"delete\" type=\"submit\">Delete</button>
                        </form>
                    </div>
                </td>
            </tr>
            {% else %}
            <tr><td colspan=\"6\">No events found.</td></tr>
            {% endfor %}
        </tbody>
    </table>
</body>
</html>
"""


REPORT_HTML = """
<!doctype html>
<html lang=\"en\">
<head>
    <meta charset=\"utf-8\">
    <title>Events Report</title>
    <style>
        body { font-family: Arial, sans-serif; margin: 32px; background: #f3f3f3; }
        h1 { margin-bottom: 12px; }
        nav a { margin-right: 12px; color: #0d6efd; text-decoration: none; }
        form, table { background: #fff; border: 1px solid #ddd; padding: 16px; border-radius: 6px; }
        form { margin-bottom: 24px; display: grid; grid-template-columns: repeat(auto-fit, minmax(220px, 1fr)); gap: 12px; }
        label { display: block; font-weight: bold; margin-bottom: 4px; }
        input, select { width: 100%; padding: 8px; box-sizing: border-box; }
        button { padding: 8px 16px; border: none; background: #0d6efd; color: #fff; border-radius: 4px; cursor: pointer; }
        table { width: 100%; border-collapse: collapse; }
        th, td { padding: 8px; border-bottom: 1px solid #eee; text-align: left; }
        tr:hover { background: #fafafa; }
        .full-width { grid-column: 1 / -1; }
    </style>
</head>
<body>
    <h1>Events Report</h1>
    <nav>
        <a href=\"{{ url_for('events') }}\">Events</a>
        <a href=\"{{ url_for('report') }}\">Report</a>
        <a href=\"{{ url_for('schema') }}\">Schema</a>
    </nav>
    <form method=\"get\" action=\"{{ url_for('report') }}\">
        <div>
            <label for=\"date_from\">Date from</label>
            <input id=\"date_from\" name=\"date_from\" type=\"date\" value=\"{{ date_from }}\">
        </div>
        <div>
            <label for=\"date_to\">Date to</label>
            <input id=\"date_to\" name=\"date_to\" type=\"date\" value=\"{{ date_to }}\">
        </div>
        <div>
            <label for=\"venue_id\">Venue</label>
            <select id=\"venue_id\" name=\"venue_id\">
                <option value=\"\">All venues</option>
                {% for venue in venues %}
                <option value=\"{{ venue.id }}\" {% if selected_venue == venue.id %}selected{% endif %}>{{ venue.name }}</option>
                {% endfor %}
            </select>
        </div>
        <div>
            <label for=\"host_id\">Host</label>
            <select id=\"host_id\" name=\"host_id\">
                <option value=\"\">All hosts</option>
                {% for host in hosts %}
                <option value=\"{{ host.id }}\" {% if selected_host == host.id %}selected{% endif %}>{{ host.name }}</option>
                {% endfor %}
            </select>
        </div>
        <div class=\"full-width\">
            <button type=\"submit\">Filter</button>
        </div>
    </form>
    <p>Total matches: {{ total }}</p>
    <table>
        <thead>
            <tr>
                <th>ID</th>
                <th>Title</th>
                <th>Date</th>
                <th>Venue</th>
                <th>Host</th>
            </tr>
        </thead>
        <tbody>
            {% for event in events %}
            <tr>
                <td>{{ event.id }}</td>
                <td>{{ event.title }}</td>
                <td>{{ event.date.strftime('%Y-%m-%d') }}</td>
                <td>{{ event.venue.name }}</td>
                <td>{{ event.host.name }}</td>
            </tr>
            {% else %}
            <tr><td colspan=\"5\">No matching events.</td></tr>
            {% endfor %}
        </tbody>
    </table>
</body>
</html>
"""


SCHEMA_HTML = """
<!doctype html>
<html lang=\"en\">
<head>
    <meta charset=\"utf-8\">
    <title>Schema</title>
    <style>
        body { font-family: Arial, sans-serif; margin: 32px; background: #fefefe; }
        nav a { margin-right: 12px; color: #0d6efd; text-decoration: none; }
        pre { background: #fff; border: 1px solid #ddd; padding: 16px; border-radius: 6px; }
    </style>
</head>
<body>
    <h1>Database Schema</h1>
    <nav>
        <a href=\"{{ url_for('events') }}\">Events</a>
        <a href=\"{{ url_for('report') }}\">Report</a>
        <a href=\"{{ url_for('schema') }}\">Schema</a>
    </nav>
    <pre>
VENUES (PK: id)
- id INTEGER PRIMARY KEY
- name TEXT NOT NULL
- capacity INTEGER

HOSTS (PK: id)
- id INTEGER PRIMARY KEY
- name TEXT NOT NULL
- email TEXT

EVENTS (PK: id)
- id INTEGER PRIMARY KEY
- title TEXT NOT NULL
- date DATE NOT NULL
- venue_id INTEGER FOREIGN KEY -> venues.id
- host_id INTEGER FOREIGN KEY -> hosts.id
    </pre>
</body>
</html>
"""


@app.route("/")
def index():
    return redirect(url_for("events"))


@app.route("/events")
def events():
    edit_id = request.args.get("edit_id", type=int)
    edit_event = Event.query.get(edit_id) if edit_id else None
    events_list = Event.query.order_by(Event.date.desc(), Event.id.desc()).all()
    venues = Venue.query.order_by(Venue.name).all()
    hosts = Host.query.order_by(Host.name).all()
    return render_template_string(
        EVENTS_HTML,
        events=events_list,
        venues=venues,
        hosts=hosts,
        edit_event=edit_event,
    )


@app.post("/events/save")
def save_event():
    event_id = request.form.get("event_id")
    title = request.form.get("title", "").strip()
    date_str = request.form.get("date", "")
    venue_id = request.form.get("venue_id")
    host_id = request.form.get("host_id")
    event_date = datetime.strptime(date_str, "%Y-%m-%d").date()
    venue_id_int = int(venue_id)
    host_id_int = int(host_id)
    if event_id:
        event = Event.query.get(int(event_id))
        if event is None:
            event = Event(title=title, date=event_date, venue_id=venue_id_int, host_id=host_id_int)
            db.session.add(event)
        else:
            event.title = title
            event.date = event_date
            event.venue_id = venue_id_int
            event.host_id = host_id_int
    else:
        event = Event(title=title, date=event_date, venue_id=venue_id_int, host_id=host_id_int)
        db.session.add(event)
    db.session.commit()
    return redirect(url_for("events"))


@app.post("/events/delete/<int:eid>")
def delete_event(eid):
    event = Event.query.get(eid)
    if event:
        db.session.delete(event)
        db.session.commit()
    return redirect(url_for("events"))


@app.route("/report")
def report():
    date_from = request.args.get("date_from") or ""
    date_to = request.args.get("date_to") or ""
    venue_id = request.args.get("venue_id", type=int)
    host_id = request.args.get("host_id", type=int)
    query = Event.query.join(Venue).join(Host)
    if date_from:
        try:
            start = datetime.strptime(date_from, "%Y-%m-%d").date()
            query = query.filter(Event.date >= start)
        except ValueError:
            date_from = ""
    if date_to:
        try:
            end = datetime.strptime(date_to, "%Y-%m-%d").date()
            query = query.filter(Event.date <= end)
        except ValueError:
            date_to = ""
    if venue_id:
        query = query.filter(Event.venue_id == venue_id)
    if host_id:
        query = query.filter(Event.host_id == host_id)
    events_list = query.order_by(Event.date.desc(), Event.id.desc()).all()
    venues = Venue.query.order_by(Venue.name).all()
    hosts = Host.query.order_by(Host.name).all()
    return render_template_string(
        REPORT_HTML,
        events=events_list,
        venues=venues,
        hosts=hosts,
        date_from=date_from,
        date_to=date_to,
        selected_venue=venue_id,
        selected_host=host_id,
        total=len(events_list),
    )


@app.route("/schema")
def schema():
    return render_template_string(SCHEMA_HTML)


if __name__ == "__main__":
    app.run(debug=True)
