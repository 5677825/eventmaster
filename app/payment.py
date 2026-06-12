# mock payment gateway
# swap in a real provider behind the same charge() method later


class PaymentGateway:
    def charge(self, amount, reference):
        raise NotImplementedError


class MockPaymentGateway(PaymentGateway):
    def charge(self, amount, reference):
        # fail on nonsense amounts then authorise everything else
        if amount is None or amount < 0:
            return {"authorised": False, "reference": reference, "amount": amount}
        return {"authorised": True, "reference": reference, "amount": amount}


def get_gateway():
    return MockPaymentGateway()
