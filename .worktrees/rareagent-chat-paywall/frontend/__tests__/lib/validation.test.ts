import {
  passwordSchema,
  emailSchema,
  fullNameSchema,
  organizationNameSchema,
  registrationStep1Schema,
  registrationStep2Schema,
  loginSchema,
} from '@/lib/validation';

describe('passwordSchema', () => {
  it('accepts valid passwords', () => {
    expect(passwordSchema.safeParse('Password1').success).toBe(true);
    expect(passwordSchema.safeParse('MySecure123').success).toBe(true);
    expect(passwordSchema.safeParse('Ab1cdefgh').success).toBe(true);
  });

  it('rejects passwords shorter than 8 characters', () => {
    const result = passwordSchema.safeParse('Pass1');
    expect(result.success).toBe(false);
    if (!result.success) {
      expect(result.error.issues[0].message).toBe('Password must be at least 8 characters');
    }
  });

  it('rejects passwords without uppercase', () => {
    const result = passwordSchema.safeParse('password1');
    expect(result.success).toBe(false);
    if (!result.success) {
      expect(result.error.issues[0].message).toBe('Password must contain at least one uppercase letter');
    }
  });

  it('rejects passwords without lowercase', () => {
    const result = passwordSchema.safeParse('PASSWORD1');
    expect(result.success).toBe(false);
    if (!result.success) {
      expect(result.error.issues[0].message).toBe('Password must contain at least one lowercase letter');
    }
  });

  it('rejects passwords without number', () => {
    const result = passwordSchema.safeParse('Password');
    expect(result.success).toBe(false);
    if (!result.success) {
      expect(result.error.issues[0].message).toBe('Password must contain at least one number');
    }
  });
});

describe('emailSchema', () => {
  it('accepts valid emails', () => {
    expect(emailSchema.safeParse('user@example.com').success).toBe(true);
    expect(emailSchema.safeParse('user.name+tag@domain.co.uk').success).toBe(true);
  });

  it('rejects invalid emails', () => {
    expect(emailSchema.safeParse('invalid').success).toBe(false);
    expect(emailSchema.safeParse('user@').success).toBe(false);
    expect(emailSchema.safeParse('@domain.com').success).toBe(false);
  });
});

describe('fullNameSchema', () => {
  it('accepts valid names', () => {
    expect(fullNameSchema.safeParse('John Doe').success).toBe(true);
    expect(fullNameSchema.safeParse('A B').success).toBe(true);
  });

  it('rejects names shorter than 2 characters', () => {
    const result = fullNameSchema.safeParse('A');
    expect(result.success).toBe(false);
    if (!result.success) {
      expect(result.error.issues[0].message).toBe('Name must be at least 2 characters');
    }
  });
});

describe('organizationNameSchema', () => {
  it('accepts valid organization names', () => {
    expect(organizationNameSchema.safeParse('Acme Inc').success).toBe(true);
    expect(organizationNameSchema.safeParse('AB').success).toBe(true);
  });

  it('rejects names shorter than 2 characters', () => {
    const result = organizationNameSchema.safeParse('A');
    expect(result.success).toBe(false);
    if (!result.success) {
      expect(result.error.issues[0].message).toBe('Organization name must be at least 2 characters');
    }
  });
});

describe('registrationStep1Schema', () => {
  it('validates complete step 1 data', () => {
    const validData = {
      email: 'user@example.com',
      password: 'Password1',
      full_name: 'John Doe',
    };
    expect(registrationStep1Schema.safeParse(validData).success).toBe(true);
  });

  it('fails for incomplete data', () => {
    const incompleteData = {
      email: 'user@example.com',
    };
    expect(registrationStep1Schema.safeParse(incompleteData).success).toBe(false);
  });
});

describe('registrationStep2Schema', () => {
  it('validates complete step 2 data', () => {
    const validData = {
      organization_name: 'Acme Inc',
      team_size: '1-5',
    };
    expect(registrationStep2Schema.safeParse(validData).success).toBe(true);
  });

  it('fails for missing team size', () => {
    const incompleteData = {
      organization_name: 'Acme Inc',
      team_size: '',
    };
    const result = registrationStep2Schema.safeParse(incompleteData);
    expect(result.success).toBe(false);
    if (!result.success) {
      expect(result.error.issues[0].message).toBe('Please select a team size');
    }
  });
});

describe('loginSchema', () => {
  it('validates complete login data', () => {
    const validData = {
      email: 'user@example.com',
      password: 'any-password',
    };
    expect(loginSchema.safeParse(validData).success).toBe(true);
  });

  it('fails for empty password', () => {
    const invalidData = {
      email: 'user@example.com',
      password: '',
    };
    const result = loginSchema.safeParse(invalidData);
    expect(result.success).toBe(false);
    if (!result.success) {
      expect(result.error.issues[0].message).toBe('Password is required');
    }
  });
});
