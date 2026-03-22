from jiraflow.core.config import settings
import sys

print("Checking Stripe Config...")
missing = []

if not settings.billing.stripe_secret_key:
    missing.append("BILLING_STRIPE_SECRET_KEY")
else:
    print("✅ BILLING_STRIPE_SECRET_KEY is set")

if not settings.billing.stripe_publishable_key:
    missing.append("BILLING_STRIPE_PUBLISHABLE_KEY")
else:
    print("✅ BILLING_STRIPE_PUBLISHABLE_KEY is set")

if not settings.billing.stripe_webhook_secret:
    missing.append("BILLING_STRIPE_WEBHOOK_SECRET")
else:
    print("✅ BILLING_STRIPE_WEBHOOK_SECRET is set")

# Check Price IDs (Required for Checkout)
price_ids = [
    "BILLING_STRIPE_PRICE_STARTER_MONTHLY",
    "BILLING_STRIPE_PRICE_STARTER_ANNUAL",
    "BILLING_STRIPE_PRICE_PRO_MONTHLY",
    "BILLING_STRIPE_PRICE_PRO_ANNUAL"
]

for pid in price_ids:
    val = getattr(settings.billing, pid.lower().replace("billing_", ""), None)
    # The config model might map these differently. Let's check settings directly or os.environ.
    # Assuming standard pydantic settings mapping: BILLING_STRIPE_PRICE_STARTER_MONTHLY -> billing.stripe_price_starter_monthly
    attr_name = pid.replace("BILLING_", "").lower()
    if not getattr(settings.billing, attr_name, None):
        missing.append(pid)
    else:
        print(f"✅ {pid} is set")

if missing:
    print(f"❌ Missing keys: {', '.join(missing)}")
    sys.exit(1)
else:
    print("🚀 All Stripe keys present!")
    sys.exit(0)
