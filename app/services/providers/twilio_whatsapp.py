from twilio.rest import Client


def _format_whatsapp(number):
    if number.startswith("whatsapp:"):
        return number
    return f"whatsapp:{number}"


def send_whatsapp(account_sid, auth_token, from_number, to_number, body):
    if not account_sid or not auth_token:
        raise ValueError("Twilio credentials missing")
    client = Client(account_sid, auth_token)
    from_number = _format_whatsapp(from_number)
    to_number = _format_whatsapp(to_number)
    message = client.messages.create(from_=from_number, to=to_number, body=body)
    return message.sid
