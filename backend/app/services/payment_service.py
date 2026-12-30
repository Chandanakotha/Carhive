class SimulatedPaymentService:
    """Stands in for a real payment provider. No money moves and no card is asked for.

    The rest of the app only calls `charge`, so a real provider such as Stripe or
    Razorpay can replace this class without changes elsewhere.
    """

    async def charge(self, amount: float) -> bool:
        return amount > 0


payment_service = SimulatedPaymentService()
