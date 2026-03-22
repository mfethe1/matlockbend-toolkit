import { create } from 'zustand';
import { persist } from 'zustand/middleware';
import type { User, Organization, Plan, Subscription, UsageStats } from './api';

interface AuthState {
  user: User | null;
  organization: Organization | null;
  isAuthenticated: boolean;
  isLoading: boolean;
  setUser: (user: User | null) => void;
  setOrganization: (org: Organization | null) => void;
  setLoading: (loading: boolean) => void;
  logout: () => void;
}

export const useAuthStore = create<AuthState>()(
  persist(
    (set) => ({
      user: null,
      organization: null,
      isAuthenticated: false,
      isLoading: true,
      setUser: (user) => set({ user, isAuthenticated: !!user }),
      setOrganization: (organization) => set({ organization }),
      setLoading: (isLoading) => set({ isLoading }),
      logout: () => set({ user: null, organization: null, isAuthenticated: false }),
    }),
    {
      name: 'auth-storage',
      partialize: (state) => ({
        user: state.user,
        organization: state.organization,
        isAuthenticated: state.isAuthenticated,
      }),
    }
  )
);

interface BillingState {
  plans: Plan[];
  currentPlan: Plan | null;
  subscription: Subscription | null;
  usage: UsageStats | null;
  billingInterval: 'monthly' | 'yearly';
  setPlans: (plans: Plan[]) => void;
  setCurrentPlan: (plan: Plan | null) => void;
  setSubscription: (subscription: Subscription | null) => void;
  setUsage: (usage: UsageStats | null) => void;
  setBillingInterval: (interval: 'monthly' | 'yearly') => void;
}

export const useBillingStore = create<BillingState>((set) => ({
  plans: [],
  currentPlan: null,
  subscription: null,
  usage: null,
  billingInterval: 'monthly',
  setPlans: (plans) => set({ plans }),
  setCurrentPlan: (currentPlan) => set({ currentPlan }),
  setSubscription: (subscription) => set({ subscription }),
  setUsage: (usage) => set({ usage }),
  setBillingInterval: (billingInterval) => set({ billingInterval }),
}));

interface UIState {
  sidebarOpen: boolean;
  mobileMenuOpen: boolean;
  theme: 'light' | 'dark' | 'system';
  toggleSidebar: () => void;
  toggleMobileMenu: () => void;
  setTheme: (theme: 'light' | 'dark' | 'system') => void;
}

export const useUIStore = create<UIState>()(
  persist(
    (set) => ({
      sidebarOpen: true,
      mobileMenuOpen: false,
      theme: 'system',
      toggleSidebar: () => set((state) => ({ sidebarOpen: !state.sidebarOpen })),
      toggleMobileMenu: () => set((state) => ({ mobileMenuOpen: !state.mobileMenuOpen })),
      setTheme: (theme) => set({ theme }),
    }),
    {
      name: 'ui-storage',
      partialize: (state) => ({
        sidebarOpen: state.sidebarOpen,
        theme: state.theme,
      }),
    }
  )
);
