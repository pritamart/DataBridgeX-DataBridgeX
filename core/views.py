# views.py

from django.shortcuts import render, redirect
from django.contrib.auth.decorators import login_required
from django.contrib.auth import login
from django.views.generic import CreateView
from django.urls import reverse_lazy
from django.http import JsonResponse, FileResponse
from django.views.decorators.csrf import csrf_exempt
from django.contrib import messages

from .forms import SignUpForm, ConnectionForm
from .models import Connection, CONNECTOR_CHOICES
from .connectors import CONNECTOR_REGISTRY, MySQLConnector, PostgresConnector

import csv, json, io
from sqlalchemy import create_engine, text
import pandas as pd
from pymongo import MongoClient


# -------------------------------
# User Signup
# -------------------------------
class SignUpView(CreateView):
    form_class = SignUpForm
    template_name = "registration/signup.html"
    success_url = reverse_lazy("home")

    def form_valid(self, form):
        response = super().form_valid(form)
        login(self.request, self.object)
        return response


# -------------------------------
# Home Page
# -------------------------------
def home(request):
    return render(request, "home.html")


# -------------------------------
# Manage Connectors
# -------------------------------
@login_required
def connectors_page(request):
    connectors = [choice[1] for choice in CONNECTOR_CHOICES]
    connector_counts = {
        c[1]: Connection.objects.filter(connector_type=c[0]).count()
        for c in CONNECTOR_CHOICES
    }

    if request.method == "POST":
        form = ConnectionForm(request.POST)
        if form.is_valid():
            conn = form.save(commit=False)
            conn.created_by = request.user
            conn.params = {
                "host": form.cleaned_data.get("host", ""),
                "port": form.cleaned_data.get("port", ""),
                "database": form.cleaned_data.get("database", ""),
                "url": form.cleaned_data.get("url", ""),
                "username": form.cleaned_data.get("username", ""),
                "password": form.cleaned_data.get("password", ""),
            }
            conn.save()
            messages.success(request, "Connection saved successfully!")
            return redirect("connectors")
    else:
        form = ConnectionForm()

    saved = Connection.objects.order_by("-created_at")
    return render(
        request,
        "connectors/index.html",
        {
            "connectors": connectors,
            "form": form,
            "saved": saved,
            "connector_counts": connector_counts,
        },
    )


# -------------------------------
# Transfer Page
# -------------------------------
@login_required
def transfer_page(request):
    sources = Connection.objects.all()
    dests = Connection.objects.all()
    return render(request, "transfer/index.html", {"sources": sources, "dests": dests})


# -------------------------------
# Query Page
# -------------------------------
@login_required
def query_page(request):
    conns = Connection.objects.all()
    context = {"connections": conns, "result": None}
    return render(request, "query/index.html", context)


# -------------------------------
# Test Connection (AJAX)
# -------------------------------
@login_required
def test_connection(request):
    """
    Test connector with cleaned parameters.
    Handles MySQL, Postgres, MongoDB, CSV, JSON.
    """
    if request.method != "POST":
        return JsonResponse({"ok": False, "message": "Invalid request"}, status=400)

    connector_type = request.POST.get("connector_type")
    ConnectorCls = CONNECTOR_REGISTRY.get(connector_type)
    if not ConnectorCls:
        return JsonResponse({"ok": False, "message": "Connector not supported"}, status=400)

    def get_val(key, default=""):
        return (request.POST.get(key) or "").strip() or default

    params = {}
    if connector_type in ("MySQL", "Postgres"):
        params = {
            "host": get_val("host", "127.0.0.1"),
            "port": get_val("port", "3306" if connector_type == "MySQL" else "5432"),
            "database": get_val("database"),
            "username": get_val("username"),
            "password": get_val("password"),
        }
    elif connector_type == "MongoDB":
        params = {
            "host": get_val("host", "127.0.0.1"),
            "port": get_val("port", "27017"),
            "database": get_val("database"),
            "username": get_val("username"),
            "password": get_val("password"),
        }
    elif connector_type in ("CSV", "JSON"):
        params = {"url": get_val("url")}
    else:
        params = dict(request.POST.items())

    connector = ConnectorCls(params)
    ok, msg = connector.test_connection()
    return JsonResponse({"ok": ok, "message": msg})


# -------------------------------
# Edit Connection
# -------------------------------
@login_required
def edit_connection(request, id):
    try:
        conn = Connection.objects.get(id=id, created_by=request.user)
        if request.method == "POST":
            form = ConnectionForm(request.POST, instance=conn)
            if form.is_valid():
                conn = form.save(commit=False)
                conn.created_by = request.user
                conn.params = {
                    "host": form.cleaned_data.get("host", ""),
                    "port": form.cleaned_data.get("port", ""),
                    "database": form.cleaned_data.get("database", ""),
                    "url": form.cleaned_data.get("url", ""),
                    "username": form.cleaned_data.get("username", ""),
                    "password": form.cleaned_data.get("password", ""),
                }
                conn.save()
                return JsonResponse({"ok": True, "message": "Connection updated"})
            return JsonResponse({"ok": False, "message": "Invalid form data"}, status=400)

        return JsonResponse(
            {
                "name": conn.name,
                "connector_type": conn.connector_type,
                "params": conn.params,
            }
        )
    except Connection.DoesNotExist:
        return JsonResponse({"ok": False, "message": "Connection not found"}, status=404)


# -------------------------------
# Delete Connection
# -------------------------------
@login_required
@csrf_exempt
def delete_connection(request, id):
    try:
        conn = Connection.objects.get(id=id, created_by=request.user)
        conn.delete()
        return JsonResponse({"ok": True, "message": "Connection deleted"})
    except Connection.DoesNotExist:
        return JsonResponse({"ok": False, "message": "Connection not found"}, status=404)


# -------------------------------
# Get Tables for a Connection
# -------------------------------
@login_required
def get_tables(request, id):
    try:
        conn = Connection.objects.get(id=id, created_by=request.user)

        # CSV/JSON case (file-based, no real tables)
        if conn.connector_type in ["CSV", "JSON"]:
            return JsonResponse({
                "ok": True,
                "tables": [conn.params.get("url", "No file selected")]
            })

        ConnectorCls = CONNECTOR_REGISTRY.get(conn.connector_type)
        if not ConnectorCls:
            return JsonResponse({"ok": False, "message": "Connector not supported"})
        connector = ConnectorCls(conn.params)
        tables = connector.list_tables()
        return JsonResponse({"ok": True, "tables": tables})
    except Connection.DoesNotExist:
        return JsonResponse({"ok": False, "message": "Connection not found"}, status=404)
    except Exception as e:
        return JsonResponse({"ok": False, "message": str(e)}, status=500)


# -------------------------------
# Upload File (CSV/JSON → DB)
# -------------------------------
@csrf_exempt
@login_required
def upload_file(request):
    if request.method == "POST":
        file = request.FILES.get("file")
        ftype = request.POST.get("type")
        dest_id = request.POST.get("dest_id")
        table = request.POST.get("table", "upload_table")

        if not file or not dest_id:
            return JsonResponse({"ok": False, "message": "Missing file or destination"})

        try:
            conn = Connection.objects.get(id=dest_id, created_by=request.user)

            # Read file into DataFrame
            if ftype == "csv":
                df = pd.read_csv(file)
            elif ftype == "json":
                df = pd.read_json(file)
            else:
                return JsonResponse({"ok": False, "message": "Unsupported file type"})

            # Save into DB
            if conn.connector_type in ["MySQL", "Postgres"]:
                engine = create_engine(conn.conn_string)
                df.to_sql(table, engine, if_exists="replace", index=False)
            elif conn.connector_type == "MongoDB":
                client = MongoClient(
                    host=conn.params.get("host"),
                    port=int(conn.params.get("port", 27017)),
                    username=conn.params.get("username"),
                    password=conn.params.get("password"),
                )
                db = client[conn.params["database"]]
                db[table].insert_many(df.to_dict("records"))

            return JsonResponse({"ok": True, "rows": len(df)})
        except Exception as e:
            return JsonResponse({"ok": False, "message": str(e)})

    return JsonResponse({"ok": False, "message": "Invalid request"})


# -------------------------------
# Export Table to CSV/JSON
# -------------------------------
@login_required
def export_file(request):
    ftype = request.GET.get("type", "csv")
    source_id = request.GET.get("source_id")
    table = request.GET.get("table")

    if not source_id or not table:
        return JsonResponse({"ok": False, "message": "Missing source or table"})

    try:
        conn = Connection.objects.get(id=source_id, created_by=request.user)

        # Read table
        if conn.connector_type in ["MySQL", "Postgres"]:
            engine = create_engine(conn.conn_string)
            df = pd.read_sql_table(table, engine)
        elif conn.connector_type == "MongoDB":
            client = MongoClient(
                host=conn.params.get("host"),
                port=int(conn.params.get("port", 27017)),
                username=conn.params.get("username"),
                password=conn.params.get("password"),
            )
            db = client[conn.params["database"]]
            docs = list(db[table].find({}, {"_id": 0}))
            df = pd.DataFrame(docs)
        else:
            return JsonResponse({"ok": False, "message": "Only DB export supported"})

        # Export
        if ftype == "csv":
            buffer = io.StringIO()
            df.to_csv(buffer, index=False)
            buffer.seek(0)
            return FileResponse(io.BytesIO(buffer.getvalue().encode()), as_attachment=True, filename=f"{table}.csv")

        elif ftype == "json":
            buffer = io.BytesIO(df.to_json(orient="records", indent=2).encode())
            return FileResponse(buffer, as_attachment=True, filename=f"{table}.json")

        return JsonResponse({"ok": False, "message": "Invalid type"})
    except Exception as e:
        return JsonResponse({"ok": False, "message": str(e)})


# -------------------------------
# Build SQLAlchemy Connection String
# -------------------------------
# utils for building connection strings
def build_conn_string(conn: Connection):
    """Build SQLAlchemy connection string from Connection.params"""
    params = conn.params or {}
    user = params.get("username", "")
    pwd = params.get("password", "")
    host = params.get("host", "127.0.0.1")
    port = params.get("port", "")
    db   = params.get("database", "")

    if conn.connector_type == "MySQL":
        return f"mysql+pymysql://{user}:{pwd}@{host}:{port}/{db}"
    elif conn.connector_type == "Postgres":
        return f"postgresql://{user}:{pwd}@{host}:{port}/{db}"
    elif conn.connector_type == "SQLite":
        return f"sqlite:///{db}.db"
    else:
        raise Exception("Unsupported connector type")



# -------------------------------
# Get Connector Instance
# -------------------------------
def get_connector(conn: Connection):
    params = {
        "host": conn.params.get("host"),
        "port": conn.params.get("port"),
        "username": conn.params.get("username"),
        "password": conn.params.get("password"),
        "database": conn.params.get("database"),
    }
    if conn.connector_type == "MySQL":
        return MySQLConnector(params)
    elif conn.connector_type in ("Postgres", "PostgreSQL"):
        return PostgresConnector(params)
    else:
        raise Exception("Unsupported connector type")


# -------------------------------
# Transfer (Source → Destination)
# -------------------------------
@csrf_exempt
@login_required
def transfer(request):
    if request.method != "POST":
        return JsonResponse({"ok": False, "message": "Only POST allowed"}, status=405)

    try:
        body = json.loads(request.body.decode("utf-8"))
        source_id = body.get("sourceId")
        dest_id = body.get("destId")
        table = body.get("table")

        if not source_id or not dest_id or not table:
            return JsonResponse({"ok": False, "message": "Missing parameters"}, status=400)

        src_conn = Connection.objects.get(id=source_id)
        dst_conn = Connection.objects.get(id=dest_id)

        src = get_connector(src_conn)
        dst = get_connector(dst_conn)

        # --- Fetch data from source ---
        cols, rows = src.fetch_table(table)
        print("=== SOURCE DATA ===")
        print("Table:", table)
        print("Columns:", cols)
        for r in rows[:10]:   # only print first 10 rows to console
            print(r)

        if not rows:
            return JsonResponse({"ok": False, "message": "No rows found in source table"})

        # --- Create table in destination + insert ---
        dst.create_table_and_insert(table, cols, rows)

        return JsonResponse({
            "ok": True,
            "message": f"Transferred {len(rows)} rows from {src_conn.name} → {dst_conn.name} (table: {table})"
        })

    except Connection.DoesNotExist:
        return JsonResponse({"ok": False, "message": "Source or destination not found"}, status=404)
    except Exception as e:
        import traceback
        traceback.print_exc()
        return JsonResponse({"ok": False, "message": str(e)}, status=500)
