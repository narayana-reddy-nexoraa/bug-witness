"""An in-memory checkout. Amounts are whole rupees."""


class Checkout:
    def __init__(self):
        self.charges = []

    def pay(self, order_id, rupees):
        if not any(charged_id == order_id for charged_id, _ in self.charges):
            self.charges.append((order_id, rupees))
        return "paid"
