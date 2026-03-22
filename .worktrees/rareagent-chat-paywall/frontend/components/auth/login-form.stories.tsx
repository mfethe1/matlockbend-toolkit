import type { Meta, StoryObj } from '@storybook/react';
import { LoginForm } from './login-form';

const meta: Meta<typeof LoginForm> = {
  title: 'Auth/LoginForm',
  component: LoginForm,
  parameters: {
    layout: 'centered',
    docs: {
      description: {
        component: 'Login form with email/password and SSO options.',
      },
    },
  },
  tags: ['autodocs'],
  decorators: [
    (Story) => (
      <div className="w-[400px]">
        <Story />
      </div>
    ),
  ],
};

export default meta;
type Story = StoryObj<typeof LoginForm>;

/**
 * Default login form state
 */
export const Default: Story = {};

/**
 * Form in loading state during submission
 */
export const Loading: Story = {
  args: {
    isLoading: true,
  },
};

/**
 * Form with validation errors displayed
 */
export const WithErrors: Story = {
  args: {
    initialErrors: {
      email: 'Invalid email address',
      password: 'Password must be at least 8 characters',
    },
  },
};

/**
 * Form with SSO buttons disabled
 */
export const SSODisabled: Story = {
  args: {
    ssoEnabled: false,
  },
};

/**
 * Form with pre-filled email (e.g., from invite link)
 */
export const PrefilledEmail: Story = {
  args: {
    defaultEmail: 'invited@example.com',
  },
};

/**
 * Mobile viewport layout
 */
export const Mobile: Story = {
  parameters: {
    viewport: {
      defaultViewport: 'mobile1',
    },
  },
};

/**
 * Dark mode variant
 */
export const DarkMode: Story = {
  parameters: {
    backgrounds: { default: 'dark' },
  },
  decorators: [
    (Story) => (
      <div className="dark w-[400px]">
        <Story />
      </div>
    ),
  ],
};
