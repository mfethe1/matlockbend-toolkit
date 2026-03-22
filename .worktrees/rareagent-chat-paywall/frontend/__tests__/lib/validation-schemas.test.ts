import {
  registerSchema,
  loginSchema,
  forgotPasswordSchema,
  resetPasswordSchema,
} from '@/lib/api';

describe('Validation Schemas Edge Cases', () => {
  describe('registerSchema', () => {
    describe('email validation', () => {
      it('accepts valid email', () => {
        const result = registerSchema.safeParse({
          email: 'test@example.com',
          password: 'Password123',
          full_name: 'Test User',
        });
        expect(result.success).toBe(true);
      });

      it('accepts email with plus sign', () => {
        const result = registerSchema.safeParse({
          email: 'test+alias@example.com',
          password: 'Password123',
          full_name: 'Test User',
        });
        expect(result.success).toBe(true);
      });

      it('accepts email with subdomain', () => {
        const result = registerSchema.safeParse({
          email: 'test@mail.example.com',
          password: 'Password123',
          full_name: 'Test User',
        });
        expect(result.success).toBe(true);
      });

      it('rejects email without @', () => {
        const result = registerSchema.safeParse({
          email: 'testexample.com',
          password: 'Password123',
          full_name: 'Test User',
        });
        expect(result.success).toBe(false);
        if (!result.success) {
          expect(result.error.issues[0].message).toContain('email');
        }
      });

      it('rejects email without domain', () => {
        const result = registerSchema.safeParse({
          email: 'test@',
          password: 'Password123',
          full_name: 'Test User',
        });
        expect(result.success).toBe(false);
      });

      it('rejects empty email', () => {
        const result = registerSchema.safeParse({
          email: '',
          password: 'Password123',
          full_name: 'Test User',
        });
        expect(result.success).toBe(false);
      });
    });

    describe('password validation', () => {
      it('accepts password with all requirements', () => {
        const result = registerSchema.safeParse({
          email: 'test@example.com',
          password: 'Password123',
          full_name: 'Test User',
        });
        expect(result.success).toBe(true);
      });

      it('accepts password with special characters', () => {
        const result = registerSchema.safeParse({
          email: 'test@example.com',
          password: 'P@ssw0rd!',
          full_name: 'Test User',
        });
        expect(result.success).toBe(true);
      });

      it('accepts password at exactly 8 characters', () => {
        const result = registerSchema.safeParse({
          email: 'test@example.com',
          password: 'Abcdef1!',
          full_name: 'Test User',
        });
        expect(result.success).toBe(true);
      });

      it('rejects password shorter than 8 characters', () => {
        const result = registerSchema.safeParse({
          email: 'test@example.com',
          password: 'Pass1!',
          full_name: 'Test User',
        });
        expect(result.success).toBe(false);
        if (!result.success) {
          expect(result.error.issues.some(i => i.message.includes('8 characters'))).toBe(true);
        }
      });

      it('rejects password without uppercase', () => {
        const result = registerSchema.safeParse({
          email: 'test@example.com',
          password: 'password123',
          full_name: 'Test User',
        });
        expect(result.success).toBe(false);
        if (!result.success) {
          expect(result.error.issues.some(i => i.message.includes('uppercase'))).toBe(true);
        }
      });

      it('rejects password without lowercase', () => {
        const result = registerSchema.safeParse({
          email: 'test@example.com',
          password: 'PASSWORD123',
          full_name: 'Test User',
        });
        expect(result.success).toBe(false);
        if (!result.success) {
          expect(result.error.issues.some(i => i.message.includes('lowercase'))).toBe(true);
        }
      });

      it('rejects password without number', () => {
        const result = registerSchema.safeParse({
          email: 'test@example.com',
          password: 'PasswordABC',
          full_name: 'Test User',
        });
        expect(result.success).toBe(false);
        if (!result.success) {
          expect(result.error.issues.some(i => i.message.includes('number'))).toBe(true);
        }
      });

      it('accepts very long password', () => {
        const result = registerSchema.safeParse({
          email: 'test@example.com',
          password: 'A'.repeat(50) + 'a'.repeat(50) + '1',
          full_name: 'Test User',
        });
        expect(result.success).toBe(true);
      });
    });

    describe('full_name validation', () => {
      it('accepts name at exactly 2 characters', () => {
        const result = registerSchema.safeParse({
          email: 'test@example.com',
          password: 'Password123',
          full_name: 'Jo',
        });
        expect(result.success).toBe(true);
      });

      it('rejects name shorter than 2 characters', () => {
        const result = registerSchema.safeParse({
          email: 'test@example.com',
          password: 'Password123',
          full_name: 'J',
        });
        expect(result.success).toBe(false);
        if (!result.success) {
          expect(result.error.issues[0].message).toContain('2 characters');
        }
      });

      it('accepts name with unicode characters', () => {
        const result = registerSchema.safeParse({
          email: 'test@example.com',
          password: 'Password123',
          full_name: 'François Müller',
        });
        expect(result.success).toBe(true);
      });

      it('accepts name with apostrophe', () => {
        const result = registerSchema.safeParse({
          email: 'test@example.com',
          password: 'Password123',
          full_name: "O'Brien",
        });
        expect(result.success).toBe(true);
      });

      it('accepts name with hyphen', () => {
        const result = registerSchema.safeParse({
          email: 'test@example.com',
          password: 'Password123',
          full_name: 'Mary-Jane Watson',
        });
        expect(result.success).toBe(true);
      });

      it('rejects empty name', () => {
        const result = registerSchema.safeParse({
          email: 'test@example.com',
          password: 'Password123',
          full_name: '',
        });
        expect(result.success).toBe(false);
      });
    });

    describe('organization_name validation (optional)', () => {
      it('accepts valid organization name', () => {
        const result = registerSchema.safeParse({
          email: 'test@example.com',
          password: 'Password123',
          full_name: 'Test User',
          organization_name: 'Acme Inc',
        });
        expect(result.success).toBe(true);
      });

      it('accepts undefined organization name', () => {
        const result = registerSchema.safeParse({
          email: 'test@example.com',
          password: 'Password123',
          full_name: 'Test User',
        });
        expect(result.success).toBe(true);
      });

      it('rejects organization name shorter than 2 characters', () => {
        const result = registerSchema.safeParse({
          email: 'test@example.com',
          password: 'Password123',
          full_name: 'Test User',
          organization_name: 'A',
        });
        expect(result.success).toBe(false);
      });

      it('accepts organization name at exactly 2 characters', () => {
        const result = registerSchema.safeParse({
          email: 'test@example.com',
          password: 'Password123',
          full_name: 'Test User',
          organization_name: 'AB',
        });
        expect(result.success).toBe(true);
      });
    });
  });

  describe('loginSchema', () => {
    it('accepts valid login credentials', () => {
      const result = loginSchema.safeParse({
        email: 'test@example.com',
        password: 'anypassword',
      });
      expect(result.success).toBe(true);
    });

    it('rejects empty email', () => {
      const result = loginSchema.safeParse({
        email: '',
        password: 'password',
      });
      expect(result.success).toBe(false);
    });

    it('rejects invalid email', () => {
      const result = loginSchema.safeParse({
        email: 'notanemail',
        password: 'password',
      });
      expect(result.success).toBe(false);
    });

    it('rejects empty password', () => {
      const result = loginSchema.safeParse({
        email: 'test@example.com',
        password: '',
      });
      expect(result.success).toBe(false);
      if (!result.success) {
        expect(result.error.issues[0].message).toContain('required');
      }
    });

    it('accepts any non-empty password (no strength requirements for login)', () => {
      const result = loginSchema.safeParse({
        email: 'test@example.com',
        password: 'a',
      });
      expect(result.success).toBe(true);
    });
  });

  describe('forgotPasswordSchema', () => {
    it('accepts valid email', () => {
      const result = forgotPasswordSchema.safeParse({
        email: 'test@example.com',
      });
      expect(result.success).toBe(true);
    });

    it('rejects invalid email', () => {
      const result = forgotPasswordSchema.safeParse({
        email: 'notanemail',
      });
      expect(result.success).toBe(false);
    });

    it('rejects empty email', () => {
      const result = forgotPasswordSchema.safeParse({
        email: '',
      });
      expect(result.success).toBe(false);
    });
  });

  describe('resetPasswordSchema', () => {
    it('accepts matching passwords', () => {
      const result = resetPasswordSchema.safeParse({
        password: 'NewPassword123',
        confirmPassword: 'NewPassword123',
      });
      expect(result.success).toBe(true);
    });

    it('rejects non-matching passwords', () => {
      const result = resetPasswordSchema.safeParse({
        password: 'NewPassword123',
        confirmPassword: 'DifferentPassword123',
      });
      expect(result.success).toBe(false);
      if (!result.success) {
        expect(result.error.issues.some(i => i.message.includes("don't match"))).toBe(true);
      }
    });

    it('validates password strength on reset', () => {
      const result = resetPasswordSchema.safeParse({
        password: 'weak',
        confirmPassword: 'weak',
      });
      expect(result.success).toBe(false);
    });

    it('rejects empty confirmPassword', () => {
      const result = resetPasswordSchema.safeParse({
        password: 'NewPassword123',
        confirmPassword: '',
      });
      expect(result.success).toBe(false);
    });
  });

  describe('Type coercion and edge cases', () => {
    it('handles null values', () => {
      const result = registerSchema.safeParse({
        email: null,
        password: 'Password123',
        full_name: 'Test',
      });
      expect(result.success).toBe(false);
    });

    it('handles undefined values', () => {
      const result = registerSchema.safeParse({
        email: undefined,
        password: 'Password123',
        full_name: 'Test',
      });
      expect(result.success).toBe(false);
    });

    it('handles number where string expected', () => {
      const result = registerSchema.safeParse({
        email: 123,
        password: 'Password123',
        full_name: 'Test',
      });
      expect(result.success).toBe(false);
    });

    it('handles object where string expected', () => {
      const result = registerSchema.safeParse({
        email: { value: 'test@example.com' },
        password: 'Password123',
        full_name: 'Test',
      });
      expect(result.success).toBe(false);
    });

    it('handles array where string expected', () => {
      const result = registerSchema.safeParse({
        email: ['test@example.com'],
        password: 'Password123',
        full_name: 'Test',
      });
      expect(result.success).toBe(false);
    });

    it('strips extra properties', () => {
      const result = registerSchema.safeParse({
        email: 'test@example.com',
        password: 'Password123',
        full_name: 'Test',
        extraField: 'should be ignored',
      });
      expect(result.success).toBe(true);
    });
  });
});
