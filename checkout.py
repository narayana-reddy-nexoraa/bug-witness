"""An in-memory checkout. Amounts are whole rupees."""


class Checkout:
    def __init__(self):
        self.charges = []

    def pay(self, order_id, rupees):
        self.charges.append((order_id, rupees))
        return "paid"
