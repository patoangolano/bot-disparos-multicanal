class MetaWhatsAppClient:
    def __init__(self, access_token, phone_number_id):
        self.access_token = access_token
        self.phone_number_id = phone_number_id

    def send_message(self, to_number, body):
        raise NotImplementedError(
            "Stub: integre com a WhatsApp Cloud API usando o endpoint /messages. "
            "Veja a doc oficial da Meta para auth e payload."
        )
