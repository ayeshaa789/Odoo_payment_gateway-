from flask import Flask, request, jsonify, redirect

import requests

app = Flask(_name_)

# bKash sandbox credentials
BASE_URL = "https://tokenized.sandbox.bka.sh/v1.2.0-beta"
APP_KEY = "4f6o0cjiki2rfm34kfdadl1eqq"
APP_SECRET = "2is7hdktrekvrbljjh44ll3d9l1dtjo4pasmjvs5vl5qr3fug4b"
USERNAME = "sandboxTokenizedUser02"
PASSWORD = "sandboxTokenizedUser02@12345"

# ------------------ Grant Token ------------------
def get_grant_token():
    url = f"{BASE_URL}/tokenized/checkout/token/grant"
    headers = {
        "Content-Type": "application/json",
        "Accept": "application/json",
        "username": USERNAME,
        "password": PASSWORD
    }
    payload = {"app_key": APP_KEY, "app_secret": APP_SECRET}

    try:
        res = requests.post(url, json=payload, headers=headers, timeout=10)
        data = res.json()
        token = data.get("id_token")
        return token, data
    except Exception as e:
        return None, {"error": str(e)}

# ------------------ Grant Token Route ------------------
@app.route('/grant')
def grant():
    token, response = get_grant_token()
    success = True if token else False
    return jsonify({"success": success, "response": response})

# ------------------ Create Payment ------------------
@app.route('/create-payment')
def create_payment():
    id_token, grant_response = get_grant_token()
    if not id_token:
        return jsonify({"success": False, "grant_response": grant_response})

    url_create = f"{BASE_URL}/tokenized/checkout/create"
    headers_create = {
        "Content-Type": "application/json",
        "Accept": "application/json",
        "Authorization": f"Bearer {id_token}",
        "X-APP-Key": APP_KEY
    }

    payload_create = {
        "mode": "0000",
        "payerReference": "2",
        "callbackURL": "http://127.0.0.1:5000/checkout",
        "amount": "10",
        "currency": "BDT",
        "intent": "sale",
        "merchantInvoiceNumber": "GHDC"
    }

    try:
        res_create = requests.post(url_create, json=payload_create, headers=headers_create, timeout=10)
        create_data = res_create.json()
    except Exception as e:
        return jsonify({"success": False, "error": str(e)})

    # Redirect user to bKash payment page if bkashURL exists
    bkash_url = create_data.get("bkashURL")
    if bkash_url:
        return redirect(bkash_url)
    else:
        return jsonify({
            "success": True,
            "grant_response": grant_response,
            "create_payment_response": create_data,
            "message": "bkashURL not found, cannot redirect"
        })
@app.route("/checkout")
def checkout_callback():
    paymentID = request.args.get("paymentID")
    status = request.args.get("status")
    signature = request.args.get("signature")  # optional

    if not paymentID or not status:
        return jsonify({"error": "Missing parameters"})

    if status == "success":
        # 1. Get grant token
        id_token, grant_response = get_grant_token()
        if not id_token:
            return jsonify({"success": False, "grant_response": grant_response})

        # 2. Execute payment automatically
        url_execute = f"{BASE_URL}/tokenized/checkout/execute"
        headers_execute = {
            "Content-Type": "application/json",
            "Accept": "application/json",
            "Authorization": f"Bearer {id_token}",
            "X-APP-Key": APP_KEY
        }
        payload_execute = {"paymentID": paymentID}

        try:
            res_execute = requests.post(url_execute, json=payload_execute, headers=headers_execute, timeout=10)
            execute_data = res_execute.json()
        except Exception as e:
            return jsonify({"success": False, "error": str(e)})

        # 3. Return final confirmation
        return jsonify({
            "status": "success",
            "paymentID": paymentID,
            "grant_response": grant_response,
            "execute_payment_response": execute_data
        })

    elif status == "failure":
        return jsonify({"status": "failure", "paymentID": paymentID})

    elif status == "cancel":
        return jsonify({"status": "cancelled", "paymentID": paymentID})

    return jsonify({"status": "unknown", "paymentID": paymentID})



if _name_ == '_main_':
    app.run(debug=True)