# Plan: Complete Stripe Billing Integration (BLOCKER-003)

## Goal

Implement complete Stripe billing system for subscription management, usage tracking, and plan enforcement.

## Acceptance Criteria

- [ ] Can create Stripe customer and subscription
- [ ] Webhook events update subscription status
- [ ] Usage tracking increments on operations
- [ ] Plan limits enforced (reject over-limit requests)
- [ ] Subscription status reflected in API responses
- [ ] Invoices fetchable from Stripe
- [ ] Cancel subscription works correctly
- [ ] Integration tests pass with Stripe test mode

## Steps

### Phase 1: Billing Service Core (4 small tasks)

#### Step 1: Implement create_customer method
**Test**: Creates Stripe customer for organization
**Implementation**: Call Stripe API, store customer ID
**Done when**: Customer created in Stripe and DB updated

#### Step 2: Implement create_subscription method
**Test**: Creates subscription for customer
**Implementation**: Create checkout session, handle success
**Done when**: Subscription created and stored

#### Step 3: Implement update_subscription method
**Test**: Changes subscription plan
**Implementation**: Update Stripe subscription, update DB
**Done when**: Plan change reflected in Stripe and DB

#### Step 4: Implement cancel_subscription method
**Test**: Cancels subscription at period end
**Implementation**: Cancel in Stripe, update status
**Done when**: Subscription cancelled, access maintained until period end

### Phase 2: Webhook Handlers (5 small tasks)

#### Step 5: Handle subscription.created event
**Test**: Event updates organization subscription
**Implementation**: Parse event, update org with subscription details
**Done when**: Organization shows active subscription

#### Step 6: Handle subscription.updated event
**Test**: Plan changes reflected in database
**Implementation**: Update org plan and status
**Done when**: Database reflects new plan

#### Step 7: Handle subscription.deleted event
**Test**: Cancellation updates organization
**Implementation**: Set status to cancelled, downgrade to free
**Done when**: Organization downgraded to free plan

#### Step 8: Handle invoice.payment_succeeded event
**Test**: Successful payment extends period
**Implementation**: Log payment, update current_period_end
**Done when**: Period extended in database

#### Step 9: Handle invoice.payment_failed event
**Test**: Failed payment marks subscription past_due
**Implementation**: Update status, send notification
**Done when**: Organization marked past_due, notification sent

### Phase 3: Usage Tracking (3 small tasks)

#### Step 10: Implement record_usage method
**Test**: Usage increments stored in database
**Implementation**: Increment usage counters per event type
**Done when**: Usage counts accurate

#### Step 11: Add usage tracking to triage
**Test**: Triage increments ticket count
**Implementation**: Call record_usage after triage
**Done when**: Ticket usage tracked

#### Step 12: Add usage tracking to agent dispatch
**Test**: Agent runs increment count
**Implementation**: Call record_usage after dispatch
**Done when**: Agent usage tracked

### Phase 4: Limit Enforcement (2 small tasks)

#### Step 13: Implement limit checking
**Test**: Over-limit requests rejected with 429
**Implementation**: Check usage vs plan limits before processing
**Done when**: Limits enforced, 429 returned

#### Step 14: Add limit checks to API endpoints
**Test**: Triage and dispatch check limits
**Implementation**: Add middleware or decorator
**Done when**: All billable endpoints check limits

### Phase 5: API Routes (4 small tasks)

#### Step 15: Complete GET /billing/subscription
**Test**: Returns current subscription status
**Implementation**: Fetch from DB and Stripe, merge data
**Done when**: Accurate subscription data returned

#### Step 16: Complete POST /billing/subscribe
**Test**: Creates checkout session
**Implementation**: Create Stripe checkout, return URL
**Done when**: Checkout URL returned and works

#### Step 17: Complete GET /billing/usage
**Test**: Returns current period usage
**Implementation**: Calculate usage by event type
**Done when**: Usage data accurate

#### Step 18: Complete GET /billing/invoices
**Test**: Returns invoice list from Stripe
**Implementation**: Fetch invoices, format response
**Done when**: Invoice list returned

### Phase 6: Testing (1 task)

#### Step 19: Integration tests with Stripe test mode
**Test**: Full billing flow tested
**Implementation**: Test subscription lifecycle with test cards
**Done when**: All billing scenarios tested and passing
