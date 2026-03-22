#!/usr/bin/env python3
"""
Setup Stripe Products and Prices for JiraFlow (Test Mode).
This script is idempotent - it will find existing products by name
or create them if missing.

Usage:
    export STRIPE_SECRET_KEY="sk_test_..."
    python scripts/setup_stripe_products.py
"""
import os
import sys
import stripe

# Configuration from billing/models.py
PRODUCTS = {
    "starter": {
        "name": "JiraFlow Starter",
        "description": "For small teams getting started with automation",
        "prices": [
            {"amount": 9900, "interval": "month", "key": "STRIPE_PRICE_STARTER_MONTHLY"},
            {"amount": 99000, "interval": "year", "key": "STRIPE_PRICE_STARTER_ANNUAL"},
        ],
    },
    "pro": {
        "name": "JiraFlow Pro",
        "description": "For professional teams scaling their workflow automation",
        "prices": [
            {"amount": 19900, "interval": "month", "key": "STRIPE_PRICE_PRO_MONTHLY"},
            {"amount": 199000, "interval": "year", "key": "STRIPE_PRICE_PRO_ANNUAL"},
        ],
    },
    "team": {
        "name": "JiraFlow Team",
        "description": "For growing teams with advanced needs",
        "prices": [
            {"amount": 29900, "interval": "month", "key": "STRIPE_PRICE_TEAM_MONTHLY"},
            {"amount": 299000, "interval": "year", "key": "STRIPE_PRICE_TEAM_ANNUAL"},
        ],
    },
}

def setup_stripe():
    api_key = os.getenv("STRIPE_SECRET_KEY")
    if not api_key:
        print("❌ Error: STRIPE_SECRET_KEY environment variable not set.")
        sys.exit(1)
    
    if not api_key.startswith("sk_test_"):
        print("⚠️  WARNING: You are using a LIVE Stripe key (starts with sk_live_).")
        print("   This will create real products and prices.")
        confirm = input("   Type 'LIVE' to continue: ")
        if confirm != "LIVE":
            print("Aborted.")
            sys.exit(1)

    stripe.api_key = api_key
    env_vars = {}

    print(f"🔌 Connecting to Stripe ({api_key[:8]}...)...")

    for key, config in PRODUCTS.items():
        print(f"\n📦 Processing {config['name']}...")
        
        # 1. Find or Create Product
        search = stripe.Product.search(
            query=f"active:'true' AND name:'{config['name']}'",
            limit=1
        )
        
        if search.data:
            product = search.data[0]
            print(f"   ✅ Found existing product: {product.id}")
        else:
            product = stripe.Product.create(
                name=config['name'],
                description=config.get("description", ""),
            )
            print(f"   ✨ Created new product: {product.id}")

        # 2. Find or Create Prices
        for price_config in config["prices"]:
            interval = price_config["interval"]
            amount = price_config["amount"]
            
            # Check for existing price
            prices = stripe.Price.list(
                product=product.id,
                active=True,
                recurring={"interval": interval},
                limit=10
            )
            
            existing_price = None
            for p in prices.data:
                if p.unit_amount == amount and p.currency == "usd":
                    existing_price = p
                    break
            
            if existing_price:
                price_id = existing_price.id
                print(f"   ✅ Found {interval} price: {price_id} (${amount/100:.2f})")
            else:
                new_price = stripe.Price.create(
                    product=product.id,
                    unit_amount=amount,
                    currency="usd",
                    recurring={"interval": interval},
                )
                price_id = new_price.id
                print(f"   ✨ Created {interval} price: {price_id} (${amount/100:.2f})")

            # Store for output
            if "key" in price_config:
                env_vars[price_config["key"]] = price_id

    print("\n" + "="*60)
    print("✅  STRIPE SETUP COMPLETE")
    print("="*60)
    print("\nCopy these variables to your Railway Staging environment:\n")
    
    for key, value in env_vars.items():
        print(f"{key}={value}")

    print("\n" + "="*60)
    print("Railway CLI Command:")
    railway_args = " ".join([f"{k}={v}" for k, v in env_vars.items()])
    print(f"railway variables --service api -e staging --set {railway_args}")
    print("="*60)

if __name__ == "__main__":
    try:
        setup_stripe()
    except Exception as e:
        print(f"\n❌ Error: {str(e)}")
        sys.exit(1)
