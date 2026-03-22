import { SubscriptionService, ISubscriptionRepository, Subscription } from './service';
import Stripe from 'stripe';

// Mock Stripe
jest.mock('stripe', () => {
  return jest.fn().mockImplementation(() => ({
    subscriptions: {
      cancel: jest.fn(),
      update: jest.fn(),
      retrieve: jest.fn(),
    },
  }));
});

describe('SubscriptionService', () => {
  let service: SubscriptionService;
  let mockRepo: jest.Mocked<ISubscriptionRepository>;
  let stripeMock: any;

  beforeEach(() => {
    // Reset mocks
    jest.clearAllMocks();

    // Create mock repository
    mockRepo = {
      findById: jest.fn(),
      findByStripeId: jest.fn(),
      updateStatus: jest.fn(),
      updatePlan: jest.fn(),
    };

    // Initialize service with mock repo
    service = new SubscriptionService(mockRepo);

    // Get the mocked Stripe instance
    stripeMock = new (require('stripe'))('sk_test_123');
  });

  describe('cancelSubscription', () => {
    it('should cancel a subscription and update the database', async () => {
      const mockSub: Subscription = {
        id: 'sub_123',
        stripeSubscriptionId: 'sub_stripe_123',
        userId: 'user_1',
        planId: 'plan_basic',
        status: 'active',
        currentPeriodEnd: new Date(),
      };

      mockRepo.findById.mockResolvedValue(mockSub);
      stripeMock.subscriptions.cancel.mockResolvedValue({ status: 'canceled' });

      await service.cancelSubscription('sub_123');

      expect(mockRepo.findById).toHaveBeenCalledWith('sub_123');
      expect(stripeMock.subscriptions.cancel).toHaveBeenCalledWith('sub_stripe_123');
      expect(mockRepo.updateStatus).toHaveBeenCalledWith('sub_123', 'canceled');
    });

    it('should throw if subscription not found', async () => {
      mockRepo.findById.mockResolvedValue(null);

      await expect(service.cancelSubscription('sub_123')).rejects.toThrow('Subscription not found');
    });
  });

  describe('upgradeSubscription', () => {
    it('should upgrade a subscription with proration', async () => {
      const mockSub: Subscription = {
        id: 'sub_123',
        stripeSubscriptionId: 'sub_stripe_123',
        userId: 'user_1',
        planId: 'plan_basic',
        status: 'active',
        currentPeriodEnd: new Date(),
      };

      mockRepo.findById.mockResolvedValue(mockSub);
      stripeMock.subscriptions.retrieve.mockResolvedValue({
        items: { data: [{ id: 'si_123' }] },
      });
      stripeMock.subscriptions.update.mockResolvedValue({ status: 'active' });

      await service.upgradeSubscription('sub_123', 'price_pro', 'plan_pro');

      expect(mockRepo.findById).toHaveBeenCalledWith('sub_123');
      expect(stripeMock.subscriptions.retrieve).toHaveBeenCalledWith('sub_stripe_123');
      expect(stripeMock.subscriptions.update).toHaveBeenCalledWith('sub_stripe_123', {
        items: [{ id: 'si_123', price: 'price_pro' }],
        proration_behavior: 'always_invoice',
      });
      expect(mockRepo.updatePlan).toHaveBeenCalledWith('sub_123', 'plan_pro');
    });
  });
});
