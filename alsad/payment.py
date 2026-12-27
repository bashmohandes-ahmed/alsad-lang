"""روابط دفع Stripe وPayPal دون أي مفاتيح سرية.

Stripe: استخدم Payment Link جاهزاً من لوحة Stripe ثم أضف البريد/مرجع العميل.
PayPal: رابط Checkout قياسي أو PayPal.Me. إنشاء جلسة Stripe برمجياً يحتاج
مفتاحاً سرياً على خادمك، ولا يوضع أبداً في كود العميل أو المستودع.
"""
from __future__ import annotations

import hashlib
import hmac
from decimal import Decimal, InvalidOperation
from urllib.parse import parse_qsl, urlencode, urlparse, urlunparse

CURRENCIES = {"USD", "EUR", "GBP", "EGP", "SAR", "AED", "KWD", "QAR"}


def _amount(value) -> str:
    try:
        amount = Decimal(str(value))
    except InvalidOperation as exc:
        raise ValueError("المبلغ غير صالح") from exc
    if amount <= 0:
        raise ValueError("المبلغ يجب أن يكون أكبر من صفر")
    return format(amount.quantize(Decimal("0.01")), "f")


def _currency(value: str) -> str:
    code = str(value).upper()
    if code not in CURRENCIES:
        raise ValueError(f"عملة غير مدعومة في هذه المكتبة: {value}")
    return code


def stripe_payment_link(base_url: str, email: str | None = None,
                        client_reference_id: str | None = None) -> str:
    parsed = urlparse(base_url)
    if parsed.scheme != "https" or parsed.netloc != "buy.stripe.com":
        raise ValueError("رابط Stripe يجب أن يبدأ بـ https://buy.stripe.com/")
    params = dict(parse_qsl(parsed.query))
    if email:
        params["prefilled_email"] = email
    if client_reference_id:
        params["client_reference_id"] = client_reference_id
    return urlunparse(parsed._replace(query=urlencode(params)))


def paypal_checkout_link(business_email: str, item_name: str, amount,
                         currency: str = "USD", return_url: str | None = None,
                         cancel_url: str | None = None) -> str:
    if "@" not in business_email:
        raise ValueError("بريد PayPal التجاري غير صالح")
    params = {"cmd": "_xclick", "business": business_email, "item_name": item_name,
              "amount": _amount(amount), "currency_code": _currency(currency),
              "no_shipping": "1"}
    if return_url:
        params["return"] = return_url
    if cancel_url:
        params["cancel_return"] = cancel_url
    return "https://www.paypal.com/cgi-bin/webscr?" + urlencode(params)


def paypal_me_link(username: str, amount=None, currency: str = "USD") -> str:
    clean = username.strip().lstrip("@")
    if not clean or "/" in clean:
        raise ValueError("اسم PayPal.Me غير صالح")
    url = f"https://www.paypal.com/paypalme/{clean}"
    if amount is not None:
        url += f"/{_amount(amount)}{_currency(currency)}"
    return url


def verify_webhook_hmac(payload: bytes, signature: str, secret: str) -> bool:
    """تحقق عام من توقيع HMAC-SHA256؛ مرّر السر من بيئة الخادم فقط."""
    expected = hmac.new(secret.encode(), payload, hashlib.sha256).hexdigest()
    return hmac.compare_digest(expected, signature.strip().lower())
