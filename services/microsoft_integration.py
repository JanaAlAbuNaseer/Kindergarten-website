import requests


GRAPH_URL = "https://graph.microsoft.com/v1.0"


def graph_request(
    method,
    path,
    access_token,
    payload=None
):

    if not access_token:

        raise RuntimeError(
            "لم تتم مصادقة حساب Microsoft"
        )

    response = requests.request(
        method,
        GRAPH_URL + path,
        headers={
            "Authorization": f"Bearer {access_token}",
            "Content-Type": "application/json",
        },
        json=payload,
        timeout=30
    )

    if not response.ok:

        raise RuntimeError(
            f"Microsoft Graph HTTP {response.status_code}"
        )

    if response.status_code == 204:
        return {}

    if not response.content:
        return {}

    return response.json()


def get_profile(access_token):

    return graph_request(
        "GET",
        "/me",
        access_token
    )


def send_outlook_email(
    access_token,
    recipient,
    subject,
    body
):

    payload = {

        "message": {

            "subject": subject,

            "body": {
                "contentType": "Text",
                "content": body,
            },

            "toRecipients": [
                {
                    "emailAddress": {
                        "address": recipient
                    }
                }
            ],
        },

        "saveToSentItems": True,
    }

    return graph_request(
        "POST",
        "/me/sendMail",
        access_token,
        payload
    )


def get_workbook(
    access_token,
    workbook_id
):

    return graph_request(
        "GET",
        f"/me/drive/items/{workbook_id}",
        access_token
    )