import os
import requests
import streamlit as st
from dotenv import load_dotenv

base_dir = os.path.dirname(os.path.abspath(__file__))
root_dir = os.path.dirname(base_dir)
load_dotenv(os.path.join(root_dir, ".env"))
load_dotenv(os.path.join(base_dir, ".env"))


def get_backend_url():
    url = os.getenv("BACKEND_URL", "")
    if not url:
        try:
            url = st.secrets.get("BACKEND_URL", "")
        except Exception:
            url = ""
    return (url or "http://127.0.0.1:5000").rstrip("/")


def get_headers():
    token = st.session_state.get("token")
    if token:
        return {"Authorization": f"Bearer {token}"}
    return {}


def parse_response(resp):
    try:
        data = resp.json()
    except Exception:
        data = {"error": resp.text or f"Error {resp.status_code}"}

    if 200 <= resp.status_code < 300:
        return True, data
    return False, data.get("error", f"Request failed ({resp.status_code})")


def get_api(path, params=None):
    try:
        resp = requests.get(f"{get_backend_url()}{path}", params=params, headers=get_headers(), timeout=15)
        return parse_response(resp)
    except Exception as e:
        return False, f"Could not connect to backend: {e}"


def post_api(path, json_data=None, data=None, files=None):
    try:
        resp = requests.post(
            f"{get_backend_url()}{path}",
            json=json_data,
            data=data,
            files=files,
            headers=get_headers(),
            timeout=30,
        )
        return parse_response(resp)
    except Exception as e:
        return False, f"Could not connect to backend: {e}"


def put_api(path, json_data=None, data=None, files=None):
    try:
        resp = requests.put(
            f"{get_backend_url()}{path}",
            json=json_data,
            data=data,
            files=files,
            headers=get_headers(),
            timeout=30,
        )
        return parse_response(resp)
    except Exception as e:
        return False, f"Could not connect to backend: {e}"


def delete_api(path):
    try:
        resp = requests.delete(f"{get_backend_url()}{path}", headers=get_headers(), timeout=15)
        return parse_response(resp)
    except Exception as e:
        return False, f"Could not connect to backend: {e}"
