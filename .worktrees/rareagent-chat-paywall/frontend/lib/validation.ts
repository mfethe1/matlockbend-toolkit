/**
 * @fileoverview Validation Schemas
 *
 * Centralized Zod validation schemas for form and API validation.
 * This module prevents duplication of validation logic across components.
 *
 * @module lib/validation
 */

import { z } from 'zod';
import {
  PASSWORD_REQUIREMENTS,
  NAME_REQUIREMENTS,
  ORG_NAME_REQUIREMENTS,
} from './constants';

// ============================================================================
// Password Validation
// ============================================================================

/**
 * Password validation schema with strength requirements.
 * Enforces minimum length and character diversity.
 */
export const passwordSchema = z
  .string()
  .min(PASSWORD_REQUIREMENTS.minLength, PASSWORD_REQUIREMENTS.messages.minLength)
  .regex(PASSWORD_REQUIREMENTS.patterns.uppercase, PASSWORD_REQUIREMENTS.messages.uppercase)
  .regex(PASSWORD_REQUIREMENTS.patterns.lowercase, PASSWORD_REQUIREMENTS.messages.lowercase)
  .regex(PASSWORD_REQUIREMENTS.patterns.number, PASSWORD_REQUIREMENTS.messages.number);

/**
 * Simple password validation for login (just checks it's not empty)
 */
export const loginPasswordSchema = z.string().min(1, 'Password is required');

// ============================================================================
// Email Validation
// ============================================================================

/**
 * Email validation schema
 */
export const emailSchema = z.string().email('Invalid email address');

// ============================================================================
// Name Validation
// ============================================================================

/**
 * Full name validation schema
 */
export const fullNameSchema = z
  .string()
  .min(NAME_REQUIREMENTS.minLength, NAME_REQUIREMENTS.messages.minLength);

/**
 * Organization name validation schema
 */
export const organizationNameSchema = z
  .string()
  .min(ORG_NAME_REQUIREMENTS.minLength, ORG_NAME_REQUIREMENTS.messages.minLength);

// ============================================================================
// Form Schemas
// ============================================================================

/**
 * Registration form schema (step 1: account details)
 */
export const registrationStep1Schema = z.object({
  email: emailSchema,
  password: passwordSchema,
  full_name: fullNameSchema,
});

/**
 * Registration form schema (step 2: organization details)
 */
export const registrationStep2Schema = z.object({
  organization_name: organizationNameSchema,
  team_size: z.string().min(1, 'Please select a team size'),
});

/**
 * Full registration schema (combines step 1 and optional step 2)
 */
export const registerSchema = z.object({
  email: emailSchema,
  password: passwordSchema,
  full_name: fullNameSchema,
  organization_name: organizationNameSchema.optional(),
});

/**
 * Login form schema
 */
export const loginSchema = z.object({
  email: emailSchema,
  password: loginPasswordSchema,
});

/**
 * Forgot password form schema
 */
export const forgotPasswordSchema = z.object({
  email: emailSchema,
});

/**
 * Reset password form schema with confirmation
 */
export const resetPasswordSchema = z
  .object({
    password: passwordSchema,
    confirmPassword: z.string(),
  })
  .refine((data) => data.password === data.confirmPassword, {
    message: "Passwords don't match",
    path: ['confirmPassword'],
  });

// ============================================================================
// Type Exports
// ============================================================================

export type RegistrationStep1Data = z.infer<typeof registrationStep1Schema>;
export type RegistrationStep2Data = z.infer<typeof registrationStep2Schema>;
export type RegisterFormData = z.infer<typeof registerSchema>;
export type LoginFormData = z.infer<typeof loginSchema>;
export type ForgotPasswordFormData = z.infer<typeof forgotPasswordSchema>;
export type ResetPasswordFormData = z.infer<typeof resetPasswordSchema>;
