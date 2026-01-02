from twilio.rest import Client


def send_sms(account_sid, auth_token, from_number, to_number, body):
    if not account_sid or not auth_token:
        raise ValueError("Twilio credentials missing")
    client = Client(account_sid, auth_token)
    to_number = to_number.replace("whatsapp:", "")
    message = client.messages.create(from_=from_number, to=to_number, body=body)
    return message.sid
