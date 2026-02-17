import os
import time
import requests
from flask import Flask, request, jsonify, render_template
from dotenv import load_dotenv

load_dotenv()

app = Flask(__name__)

CLIENT_ID = os.getenv("CLIENT_ID")
CLIENT_SECRET = os.getenv("CLIENT_SECRET")
CUSTOMER_ID = os.getenv("CUSTOMER_ID")
CORPUS_ID = os.getenv("CORPUS_ID")

# -------------------------
# TOKEN CACHE
# -------------------------
access_token = None
token_expiry = 0


def get_access_token():
    global access_token, token_expiry

    if access_token and time.time() < token_expiry:
        return access_token

    url = "https://auth.vectara.com/oauth2/token"

    payload = {
        "grant_type": "client_credentials",
        "client_id": CLIENT_ID,
        "client_secret": CLIENT_SECRET
    }

    response = requests.post(url, data=payload)

    if response.status_code != 200:
        print("Token Error:", response.text)
        return None

    data = response.json()
    access_token = data.get("access_token")
    expires_in = data.get("expires_in", 3600)

    token_expiry = time.time() + expires_in - 60

    return access_token


# -------------------------
# QUERY VECTARA
# -------------------------
def query_vectara(question):
    token = get_access_token()

    if not token:
        return {"answer": "Authentication failed."}

    headers = {
        "Authorization": f"Bearer {token}",
        "Content-Type": "application/json"
    }

    body = {
        "query": [{
            "query": question,
            "start": 0,
            "num_results": 5,
            "corpus_key": [{
                "customer_id": CUSTOMER_ID,
                "corpus_id": CORPUS_ID
            }]
        }]
    }

    response = requests.post(
        "https://api.vectara.io/v1/query",
        headers=headers,
        json=body
    )

    if response.status_code != 200:
        print("Query Error:", response.text)
        return {"answer": "Failed to fetch response from Vectara."}

    result = response.json()

    try:
        responses = result["responseSet"][0]["response"]
        full_answer = "\n\n".join([r["text"] for r in responses])
        return {"answer": full_answer}
    except:
        return {"answer": "No relevant answer found."}


# -------------------------
# ROUTES
# -------------------------
@app.route("/")
def home():
    return render_template("index.html")


@app.route("/chat", methods=["POST"])
def chat():
    user_message = request.json.get("message")
    result = query_vectara(user_message)
    return jsonify(result)


# -------------------------
# RUN SERVER
# -------------------------
if __name__ == "__main__":
    app.run(debug=True)
